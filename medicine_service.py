from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any

from models.order_model import OrderInDB, OrderCreate, OrderStatus
from services.order_service import order_service
from utils.role_auth import allow_customer, allow_pharmacy, get_current_user_id

router = APIRouter()

@router.post("", response_model=OrderInDB)
async def create_order(
    order_data: OrderCreate,
    user_id: str = Depends(get_current_user_id)
):
    """Create new order"""
    # Ensure user is creating order for themselves
    if order_data.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot create order for another user"
        )
    
    return await order_service.create_order(order_data)

@router.get("/{order_id}", response_model=OrderInDB)
async def get_order(
    order_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user_id)
):
    """Get order by ID"""
    order = await order_service.get_order(order_id)
    
    # Check if user has permission to view this order
    user_role = current_user.get("role")
    if user_role == "customer" and order.user_id != current_user.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this order"
        )
    elif user_role == "pharmacy" and order.pharmacy_id != current_user.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this order"
        )
    
    return order

@router.get("/user/my-orders", response_model=List[OrderInDB])
async def get_my_orders(user_id: str = Depends(get_current_user_id)):
    """Get all orders for current user"""
    return await order_service.get_user_orders(user_id)

@router.get("/pharmacy/my-orders", response_model=List[OrderInDB])
async def get_my_pharmacy_orders(pharmacy_id: str = Depends(get_current_user_id)):
    """Get all orders for current pharmacy"""
    return await order_service.get_pharmacy_orders(pharmacy_id)

@router.patch("/{order_id}/status", response_model=OrderInDB)
async def update_order_status(
    order_id: str,
    status: OrderStatus,
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Update order status (pharmacy only)"""
    # Verify the order belongs to the pharmacy
    order = await order_service.get_order(order_id)
    if order.pharmacy_id != pharmacy_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot update order from another pharmacy"
        )
    
    return await order_service.update_order_status(order_id, status)

@router.patch("/{order_id}/assign-delivery", response_model=OrderInDB)
async def assign_delivery(
    order_id: str,
    delivery_person_id: str,
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Assign delivery person to order (pharmacy only)"""
    # Verify the order belongs to the pharmacy
    order = await order_service.get_order(order_id)
    if order.pharmacy_id != pharmacy_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot assign delivery for order from another pharmacy"
        )
    
    return await order_service.assign_delivery(order_id, delivery_person_id)

@router.patch("/{order_id}/deliver", response_model=OrderInDB)
async def mark_order_delivered(
    order_id: str,
    delivery_person_id: str = Depends(get_current_user_id)
):
    """Mark order as delivered (delivery person only)"""
    # In production, verify the delivery person is assigned to this order
    return await order_service.mark_delivered(order_id)

@router.patch("/{order_id}/cancel", response_model=OrderInDB)
async def cancel_order(
    order_id: str,
    user_id: str = Depends(get_current_user_id)
):
    """Cancel order"""
    # Verify the order belongs to the user
    order = await order_service.get_order(order_id)
    if order.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot cancel another user's order"
        )
    
    return await order_service.cancel_order(order_id)

@router.get("/pharmacy/stats", response_model=Dict[str, Any])
async def get_pharmacy_order_stats(pharmacy_id: str = Depends(get_current_user_id)):
    """Get order statistics for pharmacy"""
    return await order_service.get_order_stats(pharmacy_id)

@router.get("/admin/stats", response_model=Dict[str, Any])
async def get_admin_order_stats(current_user: Dict[str, Any] = Depends(get_current_user_id)):
    """Get order statistics (admin only)"""
    # In production, add admin role check
    return await order_service.get_order_stats()