from datetime import datetime
from typing import Optional, List

from bson import ObjectId

from database import get_events_collection, get_pending_confirmations_collection


def create_event(user_id: str, event_data: dict) -> str:
    collection = get_events_collection()
    event_data["user_id"] = user_id
    event_data["created_at"] = datetime.utcnow()
    event_data["updated_at"] = datetime.utcnow()
    result = collection.insert_one(event_data)
    return str(result.inserted_id)


def get_event_by_id(user_id: str, event_id: str) -> Optional[dict]:
    collection = get_events_collection()
    return collection.find_one({"_id": ObjectId(event_id), "user_id": user_id})


def update_event_status(user_id: str, event_id: str, status: str) -> bool:
    collection = get_events_collection()
    result = collection.update_one(
        {"_id": ObjectId(event_id), "user_id": user_id},
        {"$set": {"status": status, "updated_at": datetime.utcnow()}},
    )
    return result.modified_count > 0


def get_events_by_date_range(
    user_id: str, start_date: str, end_date: str, status: Optional[str] = "confirmed"
) -> List[dict]:
    collection = get_events_collection()
    query: dict = {"user_id": user_id, "date": {"$gte": start_date, "$lte": end_date}}
    if status:
        query["status"] = status
    return list(collection.find(query).sort("date", 1))


def get_pending_events_for_chat(user_id: str, chat_id: str) -> List[dict]:
    collection = get_events_collection()
    return list(
        collection.find({"user_id": user_id, "chat_id": chat_id, "status": "pending"})
    )


def get_all_active_events(user_id: str) -> List[dict]:
    collection = get_events_collection()
    return list(
        collection.find({"user_id": user_id, "status": {"$in": ["pending", "confirmed"]}})
    )


def store_pending_cancellation(
    user_id: str, event_id: str, event_title: str, date: str, reason: str
) -> str:
    collection = get_pending_confirmations_collection()
    doc = {
        "user_id": user_id,
        "event_id": event_id,
        "event_title": event_title,
        "date": date,
        "reason": reason,
        "created_at": datetime.utcnow(),
    }
    result = collection.insert_one(doc)
    return str(result.inserted_id)


def get_all_pending_cancellations(user_id: str) -> List[dict]:
    collection = get_pending_confirmations_collection()
    return list(collection.find({"user_id": user_id}).sort("created_at", 1))


def delete_pending_cancellation(user_id: str, event_id: str) -> None:
    collection = get_pending_confirmations_collection()
    collection.delete_many({"user_id": user_id, "event_id": event_id})
