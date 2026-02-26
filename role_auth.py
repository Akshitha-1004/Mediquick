from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status

from models.pharmacy_model import PharmacyInDB, PharmacyUpdate, PharmacyStatus
from repositories.pharmacy_repository import pharmacy_repository
from utils.security import security_utils

class PharmacyService:
    async def get_pharmacy_profile(self, pharmacy_id: str) -> Optional[PharmacyInDB]:
        """Get pharmacy profile by ID"""
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        return pharmacy

    async def update_pharmacy_profile(self, pharmacy_id: str, pharmacy_update: PharmacyUpdate) -> PharmacyInDB:
        """Update pharmacy profile"""
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        
        # Validate phone number if provided
        if pharmacy_update.phone:
            formatted_phone = security_utils.validate_phone_number(pharmacy_update.phone)
            if not formatted_phone:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid phone number format"
                )
            pharmacy_update.phone = formatted_phone
        
        # Validate pincode if provided
        if pharmacy_update.pincode and not security_utils.validate_pincode(pharmacy_update.pincode):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid pincode format"
            )
        
        updated_pharmacy = await pharmacy_repository.update_pharmacy(pharmacy_id, pharmacy_update)
        if not updated_pharmacy:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update pharmacy profile"
            )
        
        return updated_pharmacy

    async def get_pharmacies_near_location(self, latitude: float, longitude: float, radius_km: int = 10) -> List[PharmacyInDB]:
        """Get pharmacies near location"""
        if not security_utils.validate_coordinates(latitude, longitude):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid coordinates"
            )
        
        if radius_km > 50:  # Limit radius for performance
            radius_km = 50
        
        return await pharmacy_repository.get_pharmacies_near_location(latitude, longitude, radius_km)

    async def search_pharmacies(self, query: str, city: str = None) -> List[PharmacyInDB]:
        """Search pharmacies by name or location"""
        if not query and not city:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide search query or city"
            )
        
        return await pharmacy_repository.search_pharmacies(query, city)

    async def verify_pharmacy(self, pharmacy_id: str, status: PharmacyStatus, notes: str = None) -> bool:
        """Verify/update pharmacy status (admin only)"""
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        
        success = await pharmacy_repository.verify_pharmacy(pharmacy_id, status, notes)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update pharmacy status"
            )
        
        return success

    async def get_pending_pharmacies(self) -> List[PharmacyInDB]:
        """Get pending pharmacy verifications (admin only)"""
        return await pharmacy_repository.get_pharmacies_by_status(PharmacyStatus.PENDING)

    async def deactivate_pharmacy(self, pharmacy_id: str) -> bool:
        """Deactivate pharmacy account"""
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        
        success = await pharmacy_repository.delete_pharmacy(pharmacy_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to deactivate pharmacy"
            )
        
        return success

    async def get_pharmacy_stats(self) -> Dict[str, Any]:
        """Get pharmacy statistics (admin only)"""
        total_pharmacies = len(await pharmacy_repository.get_pharmacies_by_status(PharmacyStatus.VERIFIED))
        pending_pharmacies = len(await pharmacy_repository.get_pharmacies_by_status(PharmacyStatus.PENDING))
        suspended_pharmacies = len(await pharmacy_repository.get_pharmacies_by_status(PharmacyStatus.SUSPENDED))
        
        return {
            "total_verified_pharmacies": total_pharmacies,
            "pending_verifications": pending_pharmacies,
            "suspended_pharmacies": suspended_pharmacies
        }

# Global instance
pharmacy_service = PharmacyService()