from typing import List, Optional, Dict, Any
from bson import ObjectId
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorCollection

from database import get_database
from models.user_model import UserInDB, UserCreate, UserUpdate, UserRole
from utils.security import security_utils
from utils.jwt_handler import password_handler

class UserRepository:
    def __init__(self):
        self.collection_name = "users"

    async def get_collection(self) -> AsyncIOMotorCollection:
        db = await get_database()
        return db[self.collection_name]

    async def create_user(self, user: UserCreate) -> UserInDB:
        """Create new user"""
        collection = await self.get_collection()
        
        # Check if user already exists
        existing_user = await collection.find_one({
            "$or": [
                {"email": user.email},
                {"phone": user.phone}
            ]
        })
        
        if existing_user:
            raise ValueError("User with this email or phone already exists")

        # Hash password
        hashed_password = password_handler.get_password_hash(user.password)
        
        user_data = {
            "email": user.email,
            "phone": user.phone,
            "full_name": user.full_name,
            "role": user.role,
            "hashed_password": hashed_password,
            "is_verified": False,
            "is_active": True,
            "address": None,
            "location": None,
            "emergency_contacts": [],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        result = await collection.insert_one(user_data)
        
        return UserInDB(
            id=str(result.inserted_id),
            **user_data
        )

    async def get_user_by_id(self, user_id: str) -> Optional[UserInDB]:
        """Get user by ID"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(user_id):
            return None
            
        user_data = await collection.find_one({"_id": ObjectId(user_id)})
        if user_data:
            return UserInDB(
                id=str(user_data["_id"]),
                **{k: v for k, v in user_data.items() if k != "_id"}
            )
        return None

    async def get_user_by_email(self, email: str) -> Optional[UserInDB]:
        """Get user by email"""
        collection = await self.get_collection()
        user_data = await collection.find_one({"email": email})
        if user_data:
            return UserInDB(
                id=str(user_data["_id"]),
                **{k: v for k, v in user_data.items() if k != "_id"}
            )
        return None

    async def get_user_by_phone(self, phone: str) -> Optional[UserInDB]:
        """Get user by phone"""
        collection = await self.get_collection()
        user_data = await collection.find_one({"phone": phone})
        if user_data:
            return UserInDB(
                id=str(user_data["_id"]),
                **{k: v for k, v in user_data.items() if k != "_id"}
            )
        return None

    async def get_user_by_login_id(self, login_id: str) -> Optional[UserInDB]:
        """Get user by email or phone"""
        collection = await self.get_collection()
        
        user_data = await collection.find_one({
            "$or": [
                {"email": login_id},
                {"phone": login_id}
            ]
        })
        
        if user_data:
            return UserInDB(
                id=str(user_data["_id"]),
                **{k: v for k, v in user_data.items() if k != "_id"}
            )
        return None

    async def update_user(self, user_id: str, user_update: UserUpdate) -> Optional[UserInDB]:
        """Update user information"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(user_id):
            return None
            
        update_data = user_update.dict(exclude_unset=True)
        update_data["updated_at"] = datetime.utcnow()
        
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_data}
        )
        
        if result.modified_count:
            return await self.get_user_by_id(user_id)
        return None

    async def verify_user(self, user_id: str) -> bool:
        """Mark user as verified"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(user_id):
            return False
            
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"is_verified": True, "updated_at": datetime.utcnow()}}
        )
        
        return result.modified_count > 0

    async def update_password(self, user_id: str, new_password: str) -> bool:
        """Update user password"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(user_id):
            return False
            
        hashed_password = password_handler.get_password_hash(new_password)
        
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {
                "hashed_password": hashed_password,
                "updated_at": datetime.utcnow()
            }}
        )
        
        return result.modified_count > 0

    async def add_emergency_contact(self, user_id: str, contact_phone: str) -> bool:
        """Add emergency contact"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(user_id):
            return False
            
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$addToSet": {"emergency_contacts": contact_phone}}
        )
        
        return result.modified_count > 0

    async def remove_emergency_contact(self, user_id: str, contact_phone: str) -> bool:
        """Remove emergency contact"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(user_id):
            return False
            
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$pull": {"emergency_contacts": contact_phone}}
        )
        
        return result.modified_count > 0

    async def update_user_location(self, user_id: str, latitude: float, longitude: float) -> bool:
        """Update user location"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(user_id):
            return False
            
        location = {
            "type": "Point",
            "coordinates": [longitude, latitude]
        }
        
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {
                "location": location,
                "updated_at": datetime.utcnow()
            }}
        )
        
        return result.modified_count > 0

    async def delete_user(self, user_id: str) -> bool:
        """Soft delete user"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(user_id):
            return False
            
        result = await collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {
                "is_active": False,
                "updated_at": datetime.utcnow()
            }}
        )
        
        return result.modified_count > 0

    async def get_users_near_location(self, latitude: float, longitude: float, radius_km: int = 10) -> List[UserInDB]:
        """Get users near a location (for SOS functionality)"""
        collection = await self.get_collection()
        
        users = []
        async for user_data in collection.find({
            "location": {
                "$near": {
                    "$geometry": {
                        "type": "Point",
                        "coordinates": [longitude, latitude]
                    },
                    "$maxDistance": radius_km * 1000  # Convert to meters
                }
            },
            "is_active": True
        }):
            users.append(UserInDB(
                id=str(user_data["_id"]),
                **{k: v for k, v in user_data.items() if k != "_id"}
            ))
        
        return users

# Global instance
user_repository = UserRepository()