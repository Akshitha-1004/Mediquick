from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status

from models.user_model import UserInDB, UserUpdate, EmergencyContact
from repositories.user_repository import user_repository
from utils.security import security_utils

class UserService:
    async def get_user_profile(self, user_id: str) -> Optional[UserInDB]:
        """Get user profile by ID"""
        user = await user_repository.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return user

    async def update_user_profile(self, user_id: str, user_update: UserUpdate) -> UserInDB:
        """Update user profile"""
        user = await user_repository.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Validate phone number if provided
        if user_update.phone:
            formatted_phone = security_utils.validate_phone_number(user_update.phone)
            if not formatted_phone:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid phone number format"
                )
            user_update.phone = formatted_phone
        
        updated_user = await user_repository.update_user(user_id, user_update)
        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update user profile"
            )
        
        return updated_user

    async def add_emergency_contact(self, user_id: str, contact: EmergencyContact) -> bool:
        """Add emergency contact"""
        user = await user_repository.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Validate phone number
        formatted_phone = security_utils.validate_phone_number(contact.phone)
        if not formatted_phone:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid phone number format"
            )
        
        # Check if contact already exists
        if formatted_phone in user.emergency_contacts:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Emergency contact already exists"
            )
        
        # Limit to 2 emergency contacts
        if len(user.emergency_contacts) >= 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Maximum 2 emergency contacts allowed"
            )
        
        success = await user_repository.add_emergency_contact(user_id, formatted_phone)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to add emergency contact"
            )
        
        return success

    async def remove_emergency_contact(self, user_id: str, contact_phone: str) -> bool:
        """Remove emergency contact"""
        user = await user_repository.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        formatted_phone = security_utils.validate_phone_number(contact_phone)
        if not formatted_phone:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid phone number format"
            )
        
        if formatted_phone not in user.emergency_contacts:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Emergency contact not found"
            )
        
        success = await user_repository.remove_emergency_contact(user_id, formatted_phone)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to remove emergency contact"
            )
        
        return success

    async def update_user_location(self, user_id: str, latitude: float, longitude: float) -> bool:
        """Update user location"""
        user = await user_repository.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        if not security_utils.validate_coordinates(latitude, longitude):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid coordinates"
            )
        
        success = await user_repository.update_user_location(user_id, latitude, longitude)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update location"
            )
        
        return success

    async def deactivate_account(self, user_id: str) -> bool:
        """Deactivate user account"""
        user = await user_repository.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        success = await user_repository.delete_user(user_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to deactivate account"
            )
        
        return success

    async def get_users_near_location(self, latitude: float, longitude: float, radius_km: int = 10) -> List[UserInDB]:
        """Get users near location (for admin/SOS purposes)"""
        if not security_utils.validate_coordinates(latitude, longitude):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid coordinates"
            )
        
        if radius_km > 50:  # Limit radius for performance
            radius_km = 50
        
        return await user_repository.get_users_near_location(latitude, longitude, radius_km)

# Global instance
user_service = UserService()