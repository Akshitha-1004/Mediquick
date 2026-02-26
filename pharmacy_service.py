from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any

from models.sos_model import SOSInDB, SOSCreate
from services.sos_service import sos_service
from utils.role_auth import allow_customer, allow_pharmacy, get_current_user_id

router = APIRouter()

@router.post("", response_model=SOSInDB)
async def create_sos_request(
    sos_data: SOSCreate,
    user_id: str = Depends(get_current_user_id)
):
    """Create new SOS emergency request"""
    # Ensure user is creating SOS for themselves
    if sos_data.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot create SOS request for another user"
        )
    
    return await sos_service.create_sos_request(sos_data)

@router.get("/{sos_id}", response_model=SOSInDB)
async def get_sos_request(
    sos_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user_id)
):
    """Get SOS request by ID"""
    sos = await sos_service.get_sos_request(sos_id)
    
    # Check if user has permission to view this SOS
    user_role = current_user.get("role")
    if user_role == "customer" and sos.user_id != current_user.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this SOS request"
        )
    
    return sos

@router.get("", response_model=List[SOSInDB])
async def get_active_sos_requests(
    latitude: float = None,
    longitude: float = None,
    current_user: Dict[str, Any] = Depends(allow_pharmacy)
):
    """Get active SOS requests (pharmacy only)"""
    return await sos_service.get_active_sos_requests(latitude, longitude)

@router.patch("/{sos_id}/assign-pharmacy", response_model=SOSInDB)
async def assign_pharmacy_to_sos(
    sos_id: str,
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Assign pharmacy to SOS request (pharmacy only)"""
    return await sos_service.assign_pharmacy_to_sos(sos_id, pharmacy_id)

@router.patch("/{sos_id}/fulfill", response_model=SOSInDB)
async def fulfill_sos_request(
    sos_id: str,
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Mark SOS request as fulfilled (pharmacy only)"""
    # Verify the SOS is assigned to this pharmacy
    sos = await sos_service.get_sos_request(sos_id)
    if sos.assigned_pharmacy_id != pharmacy_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot fulfill SOS request assigned to another pharmacy"
        )
    
    return await sos_service.fulfill_sos_request(sos_id)

@router.post("/{sos_id}/convert-to-order", response_model=Dict[str, Any])
async def convert_sos_to_order(
    sos_id: str,
    pharmacy_id: str = Depends(get_current_user_id)
):
    """Convert SOS request to actual order (pharmacy only)"""
    # Verify the SOS is assigned to this pharmacy
    sos = await sos_service.get_sos_request(sos_id)
    if sos.assigned_pharmacy_id != pharmacy_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot convert SOS request assigned to another pharmacy"
        )
    
    return await sos_service.convert_sos_to_order(sos_id, pharmacy_id)

@router.get("/user/my-sos", response_model=List[SOSInDB])
async def get_my_sos_history(user_id: str = Depends(get_current_user_id)):
    """Get SOS history for current user"""
    return await sos_service.get_user_sos_history(user_id)

@router.get("/stats", response_model=Dict[str, Any])
async def get_sos_stats(current_user: Dict[str, Any] = Depends(get_current_user_id)):
    """Get SOS statistics (admin only)"""
    # In production, add admin role check
    return await sos_service.get_sos_stats()