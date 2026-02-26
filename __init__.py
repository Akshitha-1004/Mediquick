from typing import List, Optional, Dict, Any
from bson import ObjectId
from datetime import datetime, timedelta  # add timedelta
from motor.motor_asyncio import AsyncIOMotorCollection

from database import get_database
from models.order_model import OrderInDB, OrderCreate, OrderUpdate, OrderStatus, OrderType

class OrderRepository:
    def __init__(self):
        self.collection_name = "orders"

    async def get_collection(self) -> AsyncIOMotorCollection:
        db = await get_database()
        return db[self.collection_name]

    async def create_order(self, order: OrderCreate) -> OrderInDB:
        """Create new order"""
        collection = await self.get_collection()
        
        order_data = {
            "user_id": order.user_id,
            "pharmacy_id": order.pharmacy_id,
            "items": [item.dict() for item in order.items],
            "total_amount": order.total_amount,
            "order_type": order.order_type,
            "delivery_address": order.delivery_address,
            "delivery_location": order.delivery_location,
            "prescription_required": order.prescription_required,
            "prescription_id": order.prescription_id,
            "status": OrderStatus.PENDING,
            "delivery_person_id": None,
            "estimated_delivery_time": None,
            "actual_delivery_time": None,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }

        result = await collection.insert_one(order_data)
        
        return OrderInDB(
            id=str(result.inserted_id),
            **order_data
        )

    async def get_order_by_id(self, order_id: str) -> Optional[OrderInDB]:
        """Get order by ID"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(order_id):
            return None
            
        order_data = await collection.find_one({"_id": ObjectId(order_id)})
        if order_data:
            return OrderInDB(
                id=str(order_data["_id"]),
                **{k: v for k, v in order_data.items() if k != "_id"}
            )
        return None

    async def get_orders_by_user(self, user_id: str, limit: int = 50) -> List[OrderInDB]:
        """Get all orders for a user"""
        collection = await self.get_collection()
        
        orders = []
        async for order_data in collection.find(
            {"user_id": user_id}
        ).sort("created_at", -1).limit(limit):
            orders.append(OrderInDB(
                id=str(order_data["_id"]),
                **{k: v for k, v in order_data.items() if k != "_id"}
            ))
        
        return orders

    async def get_orders_by_pharmacy(self, pharmacy_id: str, limit: int = 50) -> List[OrderInDB]:
        """Get all orders for a pharmacy"""
        collection = await self.get_collection()
        
        orders = []
        async for order_data in collection.find(
            {"pharmacy_id": pharmacy_id}
        ).sort("created_at", -1).limit(limit):
            orders.append(OrderInDB(
                id=str(order_data["_id"]),
                **{k: v for k, v in order_data.items() if k != "_id"}
            ))
        
        return orders

    async def update_order_status(self, order_id: str, status: OrderStatus) -> bool:
        """Update order status"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(order_id):
            return False
            
        result = await collection.update_one(
            {"_id": ObjectId(order_id)},
            {"$set": {
                "status": status,
                "updated_at": datetime.utcnow()
            }}
        )
        
        return result.modified_count > 0

    async def assign_delivery_person(self, order_id: str, delivery_person_id: str, estimated_delivery_time: datetime) -> bool:
        """Assign delivery person to order"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(order_id):
            return False
            
        result = await collection.update_one(
            {"_id": ObjectId(order_id)},
            {"$set": {
                "delivery_person_id": delivery_person_id,
                "estimated_delivery_time": estimated_delivery_time,
                "status": OrderStatus.OUT_FOR_DELIVERY,
                "updated_at": datetime.utcnow()
            }}
        )
        
        return result.modified_count > 0

    async def mark_order_delivered(self, order_id: str) -> bool:
        """Mark order as delivered"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(order_id):
            return False
            
        result = await collection.update_one(
            {"_id": ObjectId(order_id)},
            {"$set": {
                "status": OrderStatus.DELIVERED,
                "actual_delivery_time": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }}
        )
        
        return result.modified_count > 0

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel order"""
        collection = await self.get_collection()
        
        if not ObjectId.is_valid(order_id):
            return False
            
        result = await collection.update_one(
            {"_id": ObjectId(order_id)},
            {"$set": {
                "status": OrderStatus.CANCELLED,
                "updated_at": datetime.utcnow()
            }}
        )
        
        return result.modified_count > 0

    async def get_orders_by_status(self, status: OrderStatus, pharmacy_id: str = None) -> List[OrderInDB]:
        """Get orders by status"""
        collection = await self.get_collection()
        
        filter_query = {"status": status}
        if pharmacy_id:
            filter_query["pharmacy_id"] = pharmacy_id
        
        orders = []
        async for order_data in collection.find(filter_query).sort("created_at", -1):
            orders.append(OrderInDB(
                id=str(order_data["_id"]),
                **{k: v for k, v in order_data.items() if k != "_id"}
            ))
        
        return orders

    async def get_sos_orders(self) -> List[OrderInDB]:
        """Get all SOS orders"""
        collection = await self.get_collection()
        
        orders = []
        async for order_data in collection.find({
            "order_type": OrderType.SOS,
            "status": {"$in": [OrderStatus.PENDING, OrderStatus.CONFIRMED, OrderStatus.PROCESSING]}
        }).sort("created_at", 1):  # Oldest first for SOS
            orders.append(OrderInDB(
                id=str(order_data["_id"]),
                **{k: v for k, v in order_data.items() if k != "_id"}
            ))
        
        return orders

    async def get_order_stats(self, pharmacy_id: str = None) -> Dict[str, Any]:
        """Get order statistics"""
        collection = await self.get_collection()
        
        filter_query = {}
        if pharmacy_id:
            filter_query["pharmacy_id"] = pharmacy_id
        
        total_orders = await collection.count_documents(filter_query)
        pending_orders = await collection.count_documents({**filter_query, "status": OrderStatus.PENDING})
        delivered_orders = await collection.count_documents({**filter_query, "status": OrderStatus.DELIVERED})
        sos_orders = await collection.count_documents({**filter_query, "order_type": OrderType.SOS})
        
        # Calculate today's orders
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_orders = await collection.count_documents({
            **filter_query,
            "created_at": {"$gte": today_start}
        })
        
        return {
            "total_orders": total_orders,
            "pending_orders": pending_orders,
            "delivered_orders": delivered_orders,
            "sos_orders": sos_orders,
            "today_orders": today_orders
        }

# Global instance
order_repository = OrderRepository()