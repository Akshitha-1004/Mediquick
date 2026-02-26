from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any

from models.user_model import UserInDB, UserUpdate, EmergencyContact
from services.user_service import user_service
from utils.role_auth import allow_customer, get_current_user_id

router = APIRouter()

@router.get("/profile", response_model=UserInDB)
async def get_user_profile(user_id: str = Depends(get_current_user_id)):
    """Get user profile"""
    return await user_service.get_user_profile(user_id)

@router.put("/profile", response_model=UserInDB)
async def update_user_profile(
    user_update: UserUpdate,
    user_id: str = Depends(get_current_user_id)
):
    """Update user profile"""
    return await user_service.update_user_profile(user_id, user_update)

@router.post("/emergency-contacts", response_model=Dict[str, Any])
async def add_emergency_contact(
    contact: EmergencyContact,
    user_id: str = Depends(get_current_user_id)
):
    """Add emergency contact"""
    success = await user_service.add_emergency_contact(user_id, contact)
    if success:
        return {"message": "Emergency contact added successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to add emergency contact"
        )

@router.delete("/emergency-contacts/{contact_phone}", response_model=Dict[str, Any])
async def remove_emergency_contact(
    contact_phone: str,
    user_id: str = Depends(get_current_user_id)
):
    """Remove emergency contact"""
    success = await user_service.remove_emergency_contact(user_id, contact_phone)
    if success:
        return {"message": "Emergency contact removed successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to remove emergency contact"
        )

@router.post("/location", response_model=Dict[str, Any])
async def update_user_location(
    latitude: float,
    longitude: float,
    user_id: str = Depends(get_current_user_id)
):
    """Update user location"""
    success = await user_service.update_user_location(user_id, latitude, longitude)
    if success:
        return {"message": "Location updated successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update location"
        )

@router.delete("/account", response_model=Dict[str, Any])
async def deactivate_account(user_id: str = Depends(get_current_user_id)):
    """Deactivate user account"""
    success = await user_service.deactivate_account(user_id)
    if success:
        return {"message": "Account deactivated successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to deactivate account"
        )

# Admin routes
@router.get("/nearby", response_model=List[UserInDB])
async def get_users_near_location(
    latitude: float,
    longitude: float,
    radius_km: int = 10,
    current_user: Dict[str, Any] = Depends(get_current_user_id)
):
    """Get users near location (admin only)"""
    # In production, add admin role check
    return await user_service.get_users_near_location(latitude, longitude, radius_km)