from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import HTTPException, status

from models.sos_model import SOSInDB, SOSCreate, SOSUpdate, SOSStatus
from repositories.sos_repository import sos_repository
from repositories.user_repository import user_repository
from repositories.pharmacy_repository import pharmacy_repository
from repositories.order_repository import order_repository
from repositories.medicine_repository import medicine_repository
from utils.otp_manager import sms_manager, email_manager
from models.order_model import OrderCreate, OrderItem, OrderType

class SOSService:
    async def create_sos_request(self, sos_data: SOSCreate) -> SOSInDB:
        """Create new SOS emergency request"""
        # Verify user exists
        user = await user_repository.get_user_by_id(sos_data.user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Verify user has emergency contacts
        if not user.emergency_contacts:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No emergency contacts found. Please add emergency contacts first."
            )
        
        # Create SOS request
        sos = await sos_repository.create_sos_request(sos_data)
        if not sos:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create SOS request"
            )
        
        # Notify emergency contacts
        for contact_phone in user.emergency_contacts:
            await sms_manager.send_emergency_alert(
                contact_phone,
                f"EMERGENCY: {user.full_name} needs {sos_data.medicine_name}. "
                f"Location: {sos_data.user_address}. Please check on them immediately."
            )
        
        # Find nearby pharmacies with the medicine
        nearby_pharmacies = await pharmacy_repository.get_pharmacies_near_location(
            sos_data.user_location["coordinates"][1],  # latitude
            sos_data.user_location["coordinates"][0],  # longitude
            10  # 10km radius
        )
        
        # Notify nearby pharmacies
        for pharmacy in nearby_pharmacies:
            # Check if pharmacy has the medicine
            medicines = await medicine_repository.search_medicines(
                sos_data.medicine_name,
                pharmacy.location["coordinates"][1],
                pharmacy.location["coordinates"][0],
                5  # 5km radius
            )
            
            if medicines:
                if pharmacy.email:
                    await email_manager.send_notification_email(
                        pharmacy.email,
                        "SOS Emergency Alert",
                        f"EMERGENCY: User needs {sos_data.medicine_name} immediately. "
                        f"User location: {sos_data.user_address}. "
                        f"Please respond ASAP. SOS ID: {sos.id}"
                    )
        
        return sos

    async def get_sos_request(self, sos_id: str) -> SOSInDB:
        """Get SOS request by ID"""
        sos = await sos_repository.get_sos_by_id(sos_id)
        if not sos:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="SOS request not found"
            )
        return sos

    async def get_active_sos_requests(self, latitude: float = None, longitude: float = None) -> List[SOSInDB]:
        """Get active SOS requests with optional location filter"""
        user_location = None
        if latitude and longitude:
            from utils.security import security_utils
            if not security_utils.validate_coordinates(latitude, longitude):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid coordinates"
                )
            user_location = {
                "type": "Point",
                "coordinates": [longitude, latitude]
            }
        
        return await sos_repository.get_active_sos_requests(user_location)

    async def assign_pharmacy_to_sos(self, sos_id: str, pharmacy_id: str) -> SOSInDB:
        """Assign pharmacy to SOS request"""
        sos = await sos_repository.get_sos_by_id(sos_id)
        if not sos:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="SOS request not found"
            )
        
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        
        # Calculate estimated delivery time (15 minutes for SOS)
        estimated_delivery = datetime.utcnow() + timedelta(minutes=15)
        
        success = await sos_repository.assign_pharmacy_to_sos(sos_id, pharmacy_id, estimated_delivery)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to assign pharmacy to SOS"
            )
        
        # Notify user
        user = await user_repository.get_user_by_id(sos.user_id)
        if user.phone:
            await sms_manager.send_otp_sms(
                user.phone,
                "",
                f"EMERGENCY: Pharmacy {pharmacy.name} is processing your SOS request for {sos.medicine_name}. "
                f"Estimated delivery: 15 minutes."
            )
        
        return await sos_repository.get_sos_by_id(sos_id)

    async def fulfill_sos_request(self, sos_id: str) -> SOSInDB:
        """Mark SOS request as fulfilled"""
        sos = await sos_repository.get_sos_by_id(sos_id)
        if not sos:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="SOS request not found"
            )
        
        if not sos.assigned_pharmacy_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="SOS request not assigned to any pharmacy"
            )
        
        success = await sos_repository.mark_sos_fulfilled(sos_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to mark SOS as fulfilled"
            )
        
        # Notify user and emergency contacts
        user = await user_repository.get_user_by_id(sos.user_id)
        if user.phone:
            await sms_manager.send_otp_sms(
                user.phone,
                "",
                f"EMERGENCY RESOLVED: Your SOS request for {sos.medicine_name} has been fulfilled."
            )
        
        for contact_phone in user.emergency_contacts:
            await sms_manager.send_emergency_alert(
                contact_phone,
                f"EMERGENCY RESOLVED: {user.full_name}'s SOS request for {sos.medicine_name} has been fulfilled."
            )
        
        return await sos_repository.get_sos_by_id(sos_id)

    async def convert_sos_to_order(self, sos_id: str, pharmacy_id: str) -> Dict[str, Any]:
        """Convert SOS request to actual order"""
        sos = await sos_repository.get_sos_by_id(sos_id)
        if not sos:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="SOS request not found"
            )
        
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        
        # Find the medicine in pharmacy
        medicines = await medicine_repository.search_medicines(
            sos.medicine_name,
            pharmacy.location["coordinates"][1],
            pharmacy.location["coordinates"][0],
            1  # 1km radius (same pharmacy)
        )
        
        if not medicines:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medicine not available in pharmacy"
            )
        
        medicine = medicines[0]  # Take the first available
        
        # Create order items
        order_item = OrderItem(
            medicine_id=medicine.id,
            medicine_name=medicine.name,
            quantity=sos.quantity,
            price=medicine.price,
            batch_number=medicine.batch_number
        )
        
        # Create SOS order
        order_data = OrderCreate(
            user_id=sos.user_id,
            pharmacy_id=pharmacy_id,
            items=[order_item],
            total_amount=medicine.price * sos.quantity,
            order_type=OrderType.SOS,
            delivery_address=sos.user_address,
            delivery_location=sos.user_location,
            prescription_required=False,
            prescription_id=None
        )
        
        # Create the order
        from services.order_service import order_service
        order = await order_service.create_order(order_data)
        
        # Mark SOS as fulfilled
        await self.fulfill_sos_request(sos_id)
        
        return {
            "sos_id": sos_id,
            "order_id": order.id,
            "message": "SOS request converted to order successfully"
        }

    async def get_user_sos_history(self, user_id: str) -> List[SOSInDB]:
        """Get SOS history for a user"""
        user = await user_repository.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return await sos_repository.get_sos_by_user(user_id)

    async def expire_old_sos_requests(self) -> int:
        """Expire old SOS requests (called by scheduled task)"""
        return await sos_repository.expire_old_sos_requests()

    async def get_sos_stats(self) -> Dict[str, Any]:
        """Get SOS statistics"""
        return await sos_repository.get_sos_stats()

# Global instance
sos_service = SOSService()