from typing import Optional, Dict, Any
from fastapi import HTTPException, status

from models.user_model import UserCreate, UserLogin, UserInDB, UserRole
from models.pharmacy_model import PharmacyCreate, PharmacyLogin, PharmacyInDB
from repositories.user_repository import user_repository
from repositories.pharmacy_repository import pharmacy_repository
from utils.jwt_handler import jwt_handler, password_handler
from utils.otp_manager import otp_manager, sms_manager, email_manager
from utils.license_verifier import license_verifier

class AuthService:
    # User Authentication
    async def register_user(self, user_data: UserCreate) -> Dict[str, Any]:
        """Register new user"""
        # Validate password strength
        if not password_handler.validate_password_strength(user_data.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 6 characters long"
            )
        
        # Create user
        user = await user_repository.create_user(user_data)
        
        # Generate OTP for phone verification
        otp = otp_manager.store_otp(user.phone, "registration")
        
        # Send OTP via SMS (mock for now)
        await sms_manager.send_otp_sms(user.phone, otp, "registration")
        
        return {
            "message": "User registered successfully. OTP sent for verification.",
            "user_id": user.id,
            "phone": user.phone
        }

    async def verify_user_otp(self, phone: str, otp: str, purpose: str) -> bool:
        """Verify user OTP"""
        if otp_manager.verify_otp(phone, otp, purpose):
            # Mark user as verified if it's registration
            if purpose == "registration":
                user = await user_repository.get_user_by_phone(phone)
                if user:
                    await user_repository.verify_user(user.id)
            return True
        return False

    async def login_user(self, login_data: UserLogin) -> Dict[str, Any]:
        """User login"""
        user = await user_repository.get_user_by_login_id(login_data.login_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is deactivated"
            )
        
        if not password_handler.verify_password(login_data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        # Generate JWT token
        token = jwt_handler.create_user_token(user.id, user.email, user.phone, user.role)
        
        return {
            "access_token": token,
            "token_type": "bearer",
            "user_id": user.id,
            "role": user.role,
            "is_verified": user.is_verified
        }

    # Pharmacy Authentication
    async def register_pharmacy(self, pharmacy_data: PharmacyCreate) -> Dict[str, Any]:
        """Register new pharmacy"""
        # Validate password strength
        if not password_handler.validate_password_strength(pharmacy_data.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 6 characters long"
            )
        
        # Verify license with government database
        license_verification = license_verifier.verify_license(
            pharmacy_data.license_number,
            pharmacy_data.dict()
        )
        
        if not license_verification.is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"License verification failed: {license_verification.verification_notes}"
            )
        
        # Create pharmacy
        pharmacy = await pharmacy_repository.create_pharmacy(pharmacy_data)
        
        # Generate OTP for phone verification
        otp = otp_manager.store_otp(pharmacy.phone, "registration")
        
        # Send OTP via SMS
        await sms_manager.send_otp_sms(pharmacy.phone, otp, "registration")
        
        return {
            "message": "Pharmacy registered successfully. OTP sent for verification.",
            "pharmacy_id": pharmacy.id,
            "phone": pharmacy.phone,
            "license_verified": True
        }

    async def verify_pharmacy_otp(self, phone: str, otp: str, purpose: str) -> bool:
        """Verify pharmacy OTP"""
        if otp_manager.verify_otp(phone, otp, purpose):
            # Mark pharmacy as verified if it's registration
            if purpose == "registration":
                pharmacy = await pharmacy_repository.get_pharmacy_by_phone(phone)
                if pharmacy:
                    await pharmacy_repository.verify_pharmacy(
                        pharmacy.id, 
                        "verified",  # This should be PharmacyStatus.VERIFIED
                        "OTP verification completed"
                    )
            return True
        return False

    async def login_pharmacy(self, login_data: PharmacyLogin) -> Dict[str, Any]:
        """Pharmacy login"""
        pharmacy = await pharmacy_repository.get_pharmacy_by_login_id(login_data.login_id)
        
        if not pharmacy:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        if not pharmacy.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is deactivated"
            )
        
        if not pharmacy.is_verified:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Pharmacy not verified yet"
            )
        
        if not password_handler.verify_password(login_data.password, pharmacy.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        # Generate JWT token
        token = jwt_handler.create_pharmacy_token(
            pharmacy.id, 
            pharmacy.license_number, 
            pharmacy.email, 
            UserRole.PHARMACY
        )
        
        return {
            "access_token": token,
            "token_type": "bearer",
            "pharmacy_id": pharmacy.id,
            "role": UserRole.PHARMACY,
            "is_verified": pharmacy.is_verified
        }

    # Common Auth Methods
    async def request_password_reset(self, login_id: str, user_type: str) -> Dict[str, Any]:
        """Request password reset OTP"""
        if user_type == "user":
            user = await user_repository.get_user_by_login_id(login_id)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            phone = user.phone
        elif user_type == "pharmacy":
            pharmacy = await pharmacy_repository.get_pharmacy_by_login_id(login_id)
            if not pharmacy:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Pharmacy not found"
                )
            phone = pharmacy.phone
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user type"
            )
        
        # Generate and send OTP
        otp = otp_manager.store_otp(phone, "password_reset")
        await sms_manager.send_otp_sms(phone, otp, "password_reset")
        
        return {
            "message": "OTP sent for password reset",
            "phone": phone[-4:]  # Return last 4 digits for security
        }

    async def reset_password(self, phone: str, otp: str, new_password: str, user_type: str) -> bool:
        """Reset password using OTP"""
        if not otp_manager.verify_otp(phone, otp, "password_reset"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP"
            )
        
        if not password_handler.validate_password_strength(new_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password must be at least 6 characters long"
            )
        
        if user_type == "user":
            user = await user_repository.get_user_by_phone(phone)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            success = await user_repository.update_password(user.id, new_password)
        elif user_type == "pharmacy":
            pharmacy = await pharmacy_repository.get_pharmacy_by_phone(phone)
            if not pharmacy:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Pharmacy not found"
                )
            success = await pharmacy_repository.update_password(pharmacy.id, new_password)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user type"
            )
        
        if success:
            otp_manager.clear_otp(phone, "password_reset")
        
        return success

# Global instance
auth_service = AuthService()