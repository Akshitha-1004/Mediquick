
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import HTTPException, status

from models.order_model import OrderInDB, OrderCreate, OrderUpdate, OrderStatus, OrderType, OrderItem
from repositories.order_repository import order_repository
from repositories.user_repository import user_repository
from repositories.pharmacy_repository import pharmacy_repository
from repositories.medicine_repository import medicine_repository
from utils.otp_manager import sms_manager, email_manager

class OrderService:
    async def create_order(self, order_data: OrderCreate) -> OrderInDB:
        """Create new order"""
        # Verify user exists
        user = await user_repository.get_user_by_id(order_data.user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Verify pharmacy exists and is verified
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(order_data.pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        
        if not pharmacy.is_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Pharmacy is not verified"
            )
        
        # Verify medicine availability and calculate total
        total_amount = 0.0
        for item in order_data.items:
            medicine = await medicine_repository.get_medicine_by_id(item.medicine_id)
            if not medicine:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Medicine {item.medicine_name} not found"
                )
            
            if medicine.pharmacy_id != order_data.pharmacy_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Medicine {item.medicine_name} does not belong to this pharmacy"
                )
            
            if not medicine.is_available:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Medicine {item.medicine_name} is not available"
                )
            
            if medicine.quantity < item.quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Not enough stock for {item.medicine_name}. Available: {medicine.quantity}"
                )
            
            if medicine.is_expired:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Medicine {item.medicine_name} is expired"
                )
            
            total_amount += item.price * item.quantity
        
        # Update order total
        order_data.total_amount = total_amount
        
        # Create order
        order = await order_repository.create_order(order_data)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create order"
            )
        
        # Update medicine quantities
        for item in order_data.items:
            medicine = await medicine_repository.get_medicine_by_id(item.medicine_id)
            new_quantity = medicine.quantity - item.quantity
            await medicine_repository.update_medicine_quantity(item.medicine_id, new_quantity)
        
        # Send notification to pharmacy
        if pharmacy.email:
            await email_manager.send_notification_email(
                pharmacy.email,
                "New Order Received",
                f"New order #{order.id} received from {user.full_name}. Total amount: ₹{total_amount}"
            )
        
        return order

    async def get_order(self, order_id: str) -> OrderInDB:
        """Get order by ID"""
        order = await order_repository.get_order_by_id(order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found"
            )
        return order

    async def get_user_orders(self, user_id: str) -> List[OrderInDB]:
        """Get all orders for a user"""
        user = await user_repository.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return await order_repository.get_orders_by_user(user_id)

    async def get_pharmacy_orders(self, pharmacy_id: str) -> List[OrderInDB]:
        """Get all orders for a pharmacy"""
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        
        return await order_repository.get_orders_by_pharmacy(pharmacy_id)

    async def update_order_status(self, order_id: str, status: OrderStatus) -> OrderInDB:
        """Update order status"""
        order = await order_repository.get_order_by_id(order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found"
            )
        
        success = await order_repository.update_order_status(order_id, status)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update order status"
            )
        
        # Notify user about status update
        user = await user_repository.get_user_by_id(order.user_id)
        if user.phone:
            await sms_manager.send_otp_sms(
                user.phone,
                "",
                f"Your order #{order_id} status updated to: {status.value}"
            )
        
        return await order_repository.get_order_by_id(order_id)

    async def assign_delivery(self, order_id: str, delivery_person_id: str) -> OrderInDB:
        """Assign delivery person to order"""
        order = await order_repository.get_order_by_id(order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found"
            )
        
        # Calculate estimated delivery time (30 minutes for normal, 15 for SOS)
        delivery_time = 30 if order.order_type == OrderType.NORMAL else 15
        estimated_delivery = datetime.utcnow() + timedelta(minutes=delivery_time)
        
        success = await order_repository.assign_delivery_person(order_id, delivery_person_id, estimated_delivery)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to assign delivery person"
            )
        
        # Notify user
        user = await user_repository.get_user_by_id(order.user_id)
        if user.phone:
            await sms_manager.send_otp_sms(
                user.phone,
                "",
                f"Your order #{order_id} is out for delivery. Estimated delivery: {delivery_time} minutes"
            )
        
        return await order_repository.get_order_by_id(order_id)

    async def mark_delivered(self, order_id: str) -> OrderInDB:
        """Mark order as delivered"""
        order = await order_repository.get_order_by_id(order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found"
            )
        
        success = await order_repository.mark_order_delivered(order_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to mark order as delivered"
            )
        
        return await order_repository.get_order_by_id(order_id)

    async def cancel_order(self, order_id: str) -> OrderInDB:
        """Cancel order and restore medicine quantities"""
        order = await order_repository.get_order_by_id(order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found"
            )
        
        if order.status not in [OrderStatus.PENDING, OrderStatus.CONFIRMED]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot cancel order in current status"
            )
        
        # Restore medicine quantities
        for item in order.items:
            medicine = await medicine_repository.get_medicine_by_id(item.medicine_id)
            if medicine:
                new_quantity = medicine.quantity + item.quantity
                await medicine_repository.update_medicine_quantity(item.medicine_id, new_quantity)
        
        success = await order_repository.cancel_order(order_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to cancel order"
            )
        
        return await order_repository.get_order_by_id(order_id)

    async def get_order_stats(self, pharmacy_id: str = None) -> Dict[str, Any]:
        """Get order statistics"""
        return await order_repository.get_order_stats(pharmacy_id)

# Global instance
order_service = OrderService()