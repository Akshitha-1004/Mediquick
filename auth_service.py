from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Dict, Any

from models.medicine_model import MedicineInDB, MedicineCreate, MedicineUpdate, MedicineSearch
from services.medicine_service import medicine_service
from utils.role_auth import allow_pharmacy, get_current_user_id, allow_customer_pharmacy

router = APIRouter()

@router.post("", response_model=MedicineInDB)
async def add_medicine(
    medicine_data: MedicineCreate,
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Add new medicine to pharmacy"""
    # Ensure pharmacy is adding medicine to their own pharmacy
    if medicine_data.pharmacy_id != pharmacy_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot add medicine to another pharmacy"
        )
    
    return await medicine_service.add_medicine(medicine_data)

@router.get("/{medicine_id}", response_model=MedicineInDB)
async def get_medicine(
    medicine_id: str,
    current_user: Dict[str, Any] = Depends(allow_customer_pharmacy)
):
    """Get medicine by ID"""
    return await medicine_service.get_medicine(medicine_id)

@router.get("/pharmacy/{pharmacy_id}", response_model=List[MedicineInDB])
async def get_pharmacy_medicines(
    pharmacy_id: str,
    include_expired: bool = Query(False, description="Include expired medicines")
):
    """Get all medicines for a pharmacy"""
    return await medicine_service.get_pharmacy_medicines(pharmacy_id, include_expired)

@router.get("/my-pharmacy/medicines", response_model=List[MedicineInDB])
async def get_my_pharmacy_medicines(
    include_expired: bool = Query(False, description="Include expired medicines"),
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Get medicines for current pharmacy"""
    return await medicine_service.get_pharmacy_medicines(pharmacy_id, include_expired)

@router.put("/{medicine_id}", response_model=MedicineInDB)
async def update_medicine(
    medicine_id: str,
    medicine_update: MedicineUpdate,
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Update medicine information"""
    # Verify the medicine belongs to the pharmacy
    medicine = await medicine_service.get_medicine(medicine_id)
    if medicine.pharmacy_id != pharmacy_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot update medicine from another pharmacy"
        )
    
    return await medicine_service.update_medicine(medicine_id, medicine_update)

@router.patch("/{medicine_id}/quantity", response_model=MedicineInDB)
async def update_medicine_quantity(
    medicine_id: str,
    new_quantity: int,
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Update medicine quantity"""
    # Verify the medicine belongs to the pharmacy
    medicine = await medicine_service.get_medicine(medicine_id)
    if medicine.pharmacy_id != pharmacy_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot update medicine from another pharmacy"
        )
    
    return await medicine_service.update_medicine_quantity(medicine_id, new_quantity)

@router.post("/search", response_model=List[MedicineInDB])
async def search_medicines(search_data: MedicineSearch):
    """Search medicines by name with location filter"""
    return await medicine_service.search_medicines(search_data)

@router.delete("/{medicine_id}", response_model=Dict[str, Any])
async def delete_medicine(
    medicine_id: str,
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Delete medicine"""
    # Verify the medicine belongs to the pharmacy
    medicine = await medicine_service.get_medicine(medicine_id)
    if medicine.pharmacy_id != pharmacy_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete medicine from another pharmacy"
        )
    
    success = await medicine_service.delete_medicine(medicine_id)
    if success:
        return {"message": "Medicine deleted successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to delete medicine"
        )

@router.get("/pharmacy/{pharmacy_id}/stats", response_model=Dict[str, Any])
async def get_medicine_stats(pharmacy_id: str):
    """Get medicine statistics for pharmacy"""
    return await medicine_service.get_medicine_stats(pharmacy_id)

@router.get("/my-pharmacy/stats", response_model=Dict[str, Any])
async def get_my_medicine_stats(pharmacy_id: str = Depends(get_current_user_id)):
    """Get medicine statistics for current pharmacy"""
    return await medicine_service.get_medicine_stats(pharmacy_id)