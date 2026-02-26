from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any

from models.pharmacy_model import PharmacyInDB, PharmacyUpdate, PharmacyStatus
from services.pharmacy_service import pharmacy_service
from utils.role_auth import allow_pharmacy, get_current_user_id, allow_admin

router = APIRouter()

@router.get("/profile", response_model=PharmacyInDB)
async def get_pharmacy_profile(pharmacy_id: str = Depends(get_current_user_id)):
    """Get pharmacy profile"""
    return await pharmacy_service.get_pharmacy_profile(pharmacy_id)

@router.put("/profile", response_model=PharmacyInDB)
async def update_pharmacy_profile(
    pharmacy_update: PharmacyUpdate,
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Update pharmacy profile"""
    return await pharmacy_service.update_pharmacy_profile(pharmacy_id, pharmacy_update)

@router.get("/nearby", response_model=List[PharmacyInDB])
async def get_pharmacies_near_location(
    latitude: float,
    longitude: float,
    radius_km: int = 10
):
    """Get pharmacies near location"""
    return await pharmacy_service.get_pharmacies_near_location(latitude, longitude, radius_km)

@router.get("/search", response_model=List[PharmacyInDB])
async def search_pharmacies(
    query: str = None,
    city: str = None
):
    """Search pharmacies by name or location"""
    return await pharmacy_service.search_pharmacies(query, city)

@router.delete("/account", response_model=Dict[str, Any])
async def deactivate_pharmacy(pharmacy_id: str = Depends(get_current_user_id)):
    """Deactivate pharmacy account"""
    success = await pharmacy_service.deactivate_pharmacy(pharmacy_id)
    if success:
        return {"message": "Pharmacy deactivated successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to deactivate pharmacy"
        )

# Admin routes
@router.put("/{pharmacy_id}/verify", response_model=Dict[str, Any])
async def verify_pharmacy(
    pharmacy_id: str,
    status: PharmacyStatus,
    notes: str = None,
    current_user: Dict[str, Any] = Depends(allow_admin)
):
    """Verify/update pharmacy status (admin only)"""
    success = await pharmacy_service.verify_pharmacy(pharmacy_id, status, notes)
    if success:
        return {"message": f"Pharmacy status updated to {status}"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update pharmacy status"
        )

@router.get("/pending", response_model=List[PharmacyInDB])
async def get_pending_pharmacies(current_user: Dict[str, Any] = Depends(allow_admin)):
    """Get pending pharmacy verifications (admin only)"""
    return await pharmacy_service.get_pending_pharmacies()

@router.get("/stats", response_model=Dict[str, Any])
async def get_pharmacy_stats(current_user: Dict[str, Any] = Depends(allow_admin)):
    """Get pharmacy statistics (admin only)"""
    return await pharmacy_service.get_pharmacy_stats()