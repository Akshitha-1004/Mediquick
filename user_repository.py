from typing import List, Optional, Dict, Any
from bson import ObjectId
from datetime import datetime, date
from motor.motor_asyncio import AsyncIOMotorCollection

from database import get_database
from models.medicine_model import MedicineInDB, MedicineCreate, MedicineUpdate

class MedicineRepository:
    def __init__(self):
        self.collection_name = "medicines"

    async def get_collection(self) -> AsyncIOMotorCollection:
        db = await get_database()
        return db[self.collection_name]

    async def create_medicine(self, medicine: MedicineCreate) -> MedicineInDB:
        """Create new medicine entry"""
        collection = await self.get_collection()
        
        # Check if batch number already exists for this pharmacy
        existing_medicine = await collection.find_one({
            "batch_number": medicine.batch_number,
            "pharmacy_id": medicine.pharmacy_id
        })
        
        if existing_medicine:
            raise ValueError("Medicine with this batch number already exists in this pharmacy")

        # Calculate expiry status
        current_date = datetime.utcnow().date()
        is_expired = medicine.expiry_date < current_date
        days_until_expiry = (medicine.expiry_date - current_date).days

        medicine_data = {
            "name": medicine.name,
            "generic_name": medicine.generic_name,
            "manufacturer": medicine.manufacturer,
            "batch_number": medicine.batch_number,
            "expiry_date": medicine.expiry_date,
            "quantity": medicine.quantity,
            "price": medicine.price,
            "prescription_required": medicine.prescription_required,
            "category": medicine.category,
            "drug_type": medicine.drug_type,
            "composition": medicine.composition,
            "pharmacy_id": medicine.pharmacy_id,
            "is_available": True,
            "is_expired": is_expired,
            "days_until_expiry": days_until_expiry,
            "expiry_notified": False,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        result = await collection.insert_one(medicine_data)
        
        return MedicineInDB(
            id=str(result.inserted_id),
            **medicine_data
        )

    async def get_medicine_by_id(self, medicine_id: str) -> Optional[MedicineInDB]:
        """Get medicine by ID"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(medicine_id):
            return None
            
        medicine_data = await collection.find_one({"_id": ObjectId(medicine_id)})
        if medicine_data:
            return MedicineInDB(
                id=str(medicine_data["_id"]),
                **{k: v for k, v in medicine_data.items() if k != "_id"}
            )
        return None

    async def get_medicines_by_pharmacy(self, pharmacy_id: str, include_expired: bool = False) -> List[MedicineInDB]:
        """Get all medicines for a pharmacy"""
        collection = await self.get_collection()
        
        filter_query = {"pharmacy_id": pharmacy_id}
        if not include_expired:
            filter_query["is_expired"] = False
        
        medicines = []
        async for medicine_data in collection.find(filter_query):
            medicines.append(MedicineInDB(
                id=str(medicine_data["_id"]),
                **{k: v for k, v in medicine_data.items() if k != "_id"}
            ))
        
        return medicines

    async def get_medicine_by_batch(self, pharmacy_id: str, batch_number: str) -> Optional[MedicineInDB]:
        """Get medicine by batch number"""
        collection = await self.get_collection()
        
        medicine_data = await collection.find_one({
            "pharmacy_id": pharmacy_id,
            "batch_number": batch_number
        })
        
        if medicine_data:
            return MedicineInDB(
                id=str(medicine_data["_id"]),
                **{k: v for k, v in medicine_data.items() if k != "_id"}
            )
        return None

    async def update_medicine(self, medicine_id: str, medicine_update: MedicineUpdate) -> Optional[MedicineInDB]:
        """Update medicine information"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(medicine_id):
            return None
            
        update_data = medicine_update.dict(exclude_unset=True)
        update_data["updated_at"] = datetime.utcnow()
        
        # Recalculate expiry status if expiry_date is updated
        if "expiry_date" in update_data:
            current_date = datetime.utcnow().date()
            update_data["is_expired"] = update_data["expiry_date"] < current_date
            update_data["days_until_expiry"] = (update_data["expiry_date"] - current_date).days
            update_data["expiry_notified"] = False  # Reset notification flag
        
        result = await collection.update_one(
            {"_id": ObjectId(medicine_id)},
            {"$set": update_data}
        )
        
        if result.modified_count:
            return await self.get_medicine_by_id(medicine_id)
        return None

    async def update_medicine_quantity(self, medicine_id: str, new_quantity: int) -> bool:
        """Update medicine quantity"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(medicine_id):
            return False
            
        result = await collection.update_one(
            {"_id": ObjectId(medicine_id)},
            {"$set": {
                "quantity": new_quantity,
                "is_available": new_quantity > 0,
                "updated_at": datetime.utcnow()
            }}
        )
        
        return result.modified_count > 0

    async def search_medicines(self, query: str, latitude: float = None, longitude: float = None, radius_km: int = 10) -> List[MedicineInDB]:
        """Search medicines by name with optional location filter"""
        collection = await self.get_collection()
        
        # First, get pharmacy IDs near location if coordinates provided
        pharmacy_ids = []
        if latitude and longitude:
            from repositories.pharmacy_repository import pharmacy_repository
            nearby_pharmacies = await pharmacy_repository.get_pharmacies_near_location(latitude, longitude, radius_km)
            pharmacy_ids = [pharmacy.id for pharmacy in nearby_pharmacies]
        
        # Build search filter
        search_filter = {
            "name": {"$regex": query, "$options": "i"},
            "is_available": True,
            "is_expired": False
        }
        
        if pharmacy_ids:
            search_filter["pharmacy_id"] = {"$in": pharmacy_ids}
        
        medicines = []
        async for medicine_data in collection.find(search_filter):
            medicines.append(MedicineInDB(
                id=str(medicine_data["_id"]),
                **{k: v for k, v in medicine_data.items() if k != "_id"}
            ))
        
        return medicines

    async def get_expiring_medicines(self, days_threshold: int = 30) -> List[MedicineInDB]:
        """Get medicines expiring within specified days"""
        collection = await self.get_collection()
        
        threshold_date = datetime.utcnow().date() + datetime.timedelta(days=days_threshold)
        
        medicines = []
        async for medicine_data in collection.find({
            "expiry_date": {"$lte": threshold_date},
            "is_expired": False,
            "expiry_notified": False
        }):
            medicines.append(MedicineInDB(
                id=str(medicine_data["_id"]),
                **{k: v for k, v in medicine_data.items() if k != "_id"}
            ))
        
        return medicines

    async def mark_expiry_notified(self, medicine_id: str) -> bool:
        """Mark expiry notification as sent"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(medicine_id):
            return False
            
        result = await collection.update_one(
            {"_id": ObjectId(medicine_id)},
            {"$set": {
                "expiry_notified": True,
                "updated_at": datetime.utcnow()
            }}
        )
        
        return result.modified_count > 0

    async def delete_medicine(self, medicine_id: str) -> bool:
        """Delete medicine entry"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(medicine_id):
            return False
            
        result = await collection.delete_one({"_id": ObjectId(medicine_id)})
        return result.deleted_count > 0

    async def get_medicine_stats(self, pharmacy_id: str) -> Dict[str, Any]:
        """Get medicine statistics for a pharmacy"""
        collection = await self.get_collection()
        
        total_medicines = await collection.count_documents({"pharmacy_id": pharmacy_id})
        available_medicines = await collection.count_documents({
            "pharmacy_id": pharmacy_id,
            "is_available": True,
            "is_expired": False
        })
        expired_medicines = await collection.count_documents({
            "pharmacy_id": pharmacy_id,
            "is_expired": True
        })
        low_stock_medicines = await collection.count_documents({
            "pharmacy_id": pharmacy_id,
            "quantity": {"$lt": 10},
            "is_available": True,
            "is_expired": False
        })
        
        return {
            "total_medicines": total_medicines,
            "available_medicines": available_medicines,
            "expired_medicines": expired_medicines,
            "low_stock_medicines": low_stock_medicines
        }

# Global instance
medicine_repository = MedicineRepository()