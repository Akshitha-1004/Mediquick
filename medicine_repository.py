from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    CUSTOMER = "customer"
    PHARMACY = "pharmacy"
    ADMIN = "admin"
    DELIVERY = "delivery"

class UserBase(BaseModel):
    email: Optional[EmailStr] = None
    phone: str = Field(..., min_length=10, max_length=15)
    full_name: str = Field(..., min_length=2, max_length=100)
    role: UserRole = UserRole.CUSTOMER

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)
    confirm_password: str
    
    @validator('confirm_password')
    def passwords_match(cls, v, values):
        if 'password' in values and v != values['password']:
            raise ValueError('passwords do not match')
        return v

class UserLogin(BaseModel):
    login_id: str  # Can be email or phone
    password: str

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    full_name: Optional[str] = None
    address: Optional[str] = None
    location: Optional[dict] = None  # For geolocation

class UserInDB(UserBase):
    id: str
    hashed_password: str
    is_verified: bool = False
    is_active: bool = True
    address: Optional[str] = None
    location: Optional[dict] = None  # {type: "Point", coordinates: [lng, lat]}
    emergency_contacts: List[str] = []  # List of phone numbers
    created_at: datetime
    updated_at: datetime

class UserResponse(UserBase):
    id: str
    is_verified: bool
    is_active: bool
    address: Optional[str] = None
    emergency_contacts: List[str] = []
    created_at: datetime
    
    class Config:
        from_attributes = True

class OTPVerification(BaseModel):
    phone: str
    otp: str = Field(..., min_length=6, max_length=6)
    purpose: str  # "registration", "password_reset", "login"

class EmergencyContact(BaseModel):
    name: str
    phone: str
    relationship: str