from typing import List, Optional, Dict, Any
from datetime import datetime, date
from fastapi import HTTPException, status

from models.medicine_model import MedicineInDB, MedicineCreate, MedicineUpdate, MedicineSearch
from repositories.medicine_repository import medicine_repository
from repositories.pharmacy_repository import pharmacy_repository
from utils.medicine_importer import medicine_importer

class MedicineService:
    async def add_medicine(self, medicine_data: MedicineCreate) -> MedicineInDB:
        """Add new medicine to pharmacy"""
        # Verify pharmacy exists
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(medicine_data.pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        
        # Validate batch number with government database
        batch_validation = medicine_importer.validate_batch(
            medicine_data.batch_number,
            medicine_data.expiry_date
        )
        
        if not batch_validation["is_valid"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Batch validation failed: {batch_validation['message']}"
            )
        
        # Auto-fill medicine name from batch database if not provided
        if not medicine_data.name and batch_validation["medicine_name"]:
            medicine_data.name = batch_validation["medicine_name"]
        
        # Check if medicine is expired
        if medicine_data.expiry_date < datetime.utcnow().date():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot add expired medicine"
            )
        
        medicine = await medicine_repository.create_medicine(medicine_data)
        if not medicine:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to add medicine"
            )
        
        return medicine

    async def get_medicine(self, medicine_id: str) -> MedicineInDB:
        """Get medicine by ID"""
        medicine = await medicine_repository.get_medicine_by_id(medicine_id)
        if not medicine:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medicine not found"
            )
        return medicine

    async def get_pharmacy_medicines(self, pharmacy_id: str, include_expired: bool = False) -> List[MedicineInDB]:
        """Get all medicines for a pharmacy"""
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        
        return await medicine_repository.get_medicines_by_pharmacy(pharmacy_id, include_expired)

    async def update_medicine(self, medicine_id: str, medicine_update: MedicineUpdate) -> MedicineInDB:
        """Update medicine information"""
        medicine = await medicine_repository.get_medicine_by_id(medicine_id)
        if not medicine:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medicine not found"
            )
        
        # Validate expiry date if provided
        if medicine_update.expiry_date and medicine_update.expiry_date < datetime.utcnow().date():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot set expiry date in the past"
            )
        
        updated_medicine = await medicine_repository.update_medicine(medicine_id, medicine_update)
        if not updated_medicine:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update medicine"
            )
        
        return updated_medicine

    async def update_medicine_quantity(self, medicine_id: str, new_quantity: int) -> MedicineInDB:
        """Update medicine quantity"""
        if new_quantity < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Quantity cannot be negative"
            )
        
        medicine = await medicine_repository.get_medicine_by_id(medicine_id)
        if not medicine:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medicine not found"
            )
        
        success = await medicine_repository.update_medicine_quantity(medicine_id, new_quantity)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update medicine quantity"
            )
        
        return await medicine_repository.get_medicine_by_id(medicine_id)

    async def search_medicines(self, search_data: MedicineSearch) -> List[MedicineInDB]:
        """Search medicines by name with location filter"""
        if not search_data.query.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Search query is required"
            )
        
        # Validate coordinates if provided
        if search_data.latitude and search_data.longitude:
            from utils.security import security_utils
            if not security_utils.validate_coordinates(search_data.latitude, search_data.longitude):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid coordinates"
                )
        
        return await medicine_repository.search_medicines(
            search_data.query,
            search_data.latitude,
            search_data.longitude,
            search_data.radius_km
        )

    async def delete_medicine(self, medicine_id: str) -> bool:
        """Delete medicine"""
        medicine = await medicine_repository.get_medicine_by_id(medicine_id)
        if not medicine:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medicine not found"
            )
        
        success = await medicine_repository.delete_medicine(medicine_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete medicine"
            )
        
        return success

    async def check_expiring_medicines(self) -> List[MedicineInDB]:
        """Check for medicines expiring soon (for notifications)"""
        return await medicine_repository.get_expiring_medicines(30)  # 30 days threshold

    async def mark_expiry_notified(self, medicine_id: str) -> bool:
        """Mark expiry notification as sent"""
        medicine = await medicine_repository.get_medicine_by_id(medicine_id)
        if not medicine:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medicine not found"
            )
        
        success = await medicine_repository.mark_expiry_notified(medicine_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update notification status"
            )
        
        return success

    async def get_medicine_stats(self, pharmacy_id: str) -> Dict[str, Any]:
        """Get medicine statistics for pharmacy"""
        pharmacy = await pharmacy_repository.get_pharmacy_by_id(pharmacy_id)
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Pharmacy not found"
            )
        
        return await medicine_repository.get_medicine_stats(pharmacy_id)

# Global instance
medicine_service = MedicineService()