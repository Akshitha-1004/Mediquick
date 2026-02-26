from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime, date

class MedicineBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    generic_name: Optional[str] = None
    manufacturer: Optional[str] = None
    batch_number: str = Field(..., min_length=3)
    expiry_date: date
    quantity: int = Field(..., gt=0)
    price: float = Field(..., gt=0)
    prescription_required: bool = False
    category: Optional[str] = None
    drug_type: Optional[str] = None  # From your dataset: "Tablet", "Capsule", etc.
    composition: Optional[str] = None

class MedicineCreate(MedicineBase):
    pharmacy_id: str

class MedicineUpdate(BaseModel):
    quantity: Optional[int] = None
    price: Optional[float] = None
    expiry_date: Optional[date] = None
    is_available: Optional[bool] = None

class MedicineInDB(MedicineBase):
    id: str
    pharmacy_id: str
    is_available: bool = True
    is_expired: bool = False
    days_until_expiry: int = 0
    expiry_notified: bool = False  # Track if 1-month notification sent
    created_at: datetime
    updated_at: datetime

class MedicineResponse(MedicineBase):
    id: str
    pharmacy_id: str
    is_available: bool
    is_expired: bool
    days_until_expiry: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class MedicineSearch(BaseModel):
    query: str = Field(..., min_length=1)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    radius_km: int = 10
    include_expired: bool = False

class MedicineBatch(BaseModel):
    """From your medicine dataset structure"""
    drug_name: str
    batch_number: str
    manufacture_date: Optional[date] = None
    expiry_date: date
    manufacturer: str
    manufacturer_address: str
    state: str
    quality_status: str  # "STANDARD", "NOT OF STANDARD QUALITY", "MISBRANDED"
    test_date: Optional[datetime] = None
    remarks: Optional[str] = None

class PrescriptionBase(BaseModel):
    user_id: str
    image_url: str  # URL to uploaded prescription image
    description: Optional[str] = None
    prescribed_medicines: List[dict] = []  # Medicines from prescription

class PrescriptionInDB(PrescriptionBase):
    id: str
    medicines: List[dict] = []  # Extracted medicine information
    is_verified: bool = False
    created_at: datetime
    expiry_notified: bool = False

class PrescriptionResponse(PrescriptionBase):
    id: str
    medicines: List[dict]
    is_verified: bool
    created_at: datetime