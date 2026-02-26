from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any

from models.user_model import UserCreate, UserLogin, OTPVerification
from models.pharmacy_model import PharmacyCreate, PharmacyLogin
from services.auth_service import auth_service
from utils.role_auth import get_current_user

router = APIRouter()

# User Authentication Routes
@router.post("/user/register", response_model=Dict[str, Any])
async def register_user(user_data: UserCreate):
    """Register new user"""
    return await auth_service.register_user(user_data)

@router.post("/user/verify-otp", response_model=Dict[str, Any])
async def verify_user_otp(otp_data: OTPVerification):
    """Verify user OTP"""
    success = await auth_service.verify_user_otp(otp_data.phone, otp_data.otp, otp_data.purpose)
    if success:
        return {"message": "OTP verified successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP"
        )

@router.post("/user/login", response_model=Dict[str, Any])
async def login_user(login_data: UserLogin):
    """User login"""
    return await auth_service.login_user(login_data)

# Pharmacy Authentication Routes
@router.post("/pharmacy/register", response_model=Dict[str, Any])
async def register_pharmacy(pharmacy_data: PharmacyCreate):
    """Register new pharmacy"""
    return await auth_service.register_pharmacy(pharmacy_data)

@router.post("/pharmacy/verify-otp", response_model=Dict[str, Any])
async def verify_pharmacy_otp(otp_data: OTPVerification):
    """Verify pharmacy OTP"""
    success = await auth_service.verify_pharmacy_otp(otp_data.phone, otp_data.otp, otp_data.purpose)
    if success:
        return {"message": "OTP verified successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP"
        )

@router.post("/pharmacy/login", response_model=Dict[str, Any])
async def login_pharmacy(login_data: PharmacyLogin):
    """Pharmacy login"""
    return await auth_service.login_pharmacy(login_data)

# Common Authentication Routes
@router.post("/password-reset/request")
async def request_password_reset(login_id: str, user_type: str):
    """Request password reset OTP"""
    return await auth_service.request_password_reset(login_id, user_type)

@router.post("/password-reset/confirm")
async def reset_password(phone: str, otp: str, new_password: str, user_type: str):
    """Reset password using OTP"""
    success = await auth_service.reset_password(phone, otp, new_password, user_type)
    if success:
        return {"message": "Password reset successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to reset password"
        )

@router.get("/me")
async def get_current_user_info(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Get current user information"""
    return current_user