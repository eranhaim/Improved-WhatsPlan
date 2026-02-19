from datetime import datetime
from typing import Optional, List

from bson import ObjectId

from database import get_events_collection, get_pending_confirmations_collection


def create_event(event_data: dict) -> str:
    collection = get_events_collection()
    event_data["created_at"] = datetime.utcnow()
    event_data["updated_at"] = datetime.utcnow()
    result = collection.insert_one(event_data)
    return str(result.inserted_id)


def get_event_by_id(event_id: str) -> Optional[dict]:
    collection = get_events_collection()
    return collection.find_one({"_id": ObjectId(event_id)})


def update_event_status(event_id: str, status: str) -> bool:
    collection = get_events_collection()
    result = collection.update_one(
        {"_id": ObjectId(event_id)},
        {"$set": {"status": status, "updated_at": datetime.utcnow()}},
    )
    return result.modified_count > 0


def get_events_by_date_range(
    start_date: str, end_date: str, status: Optional[str] = "confirmed"
) -> List[dict]:
    collection = get_events_collection()
    query: dict = {"date": {"$gte": start_date, "$lte": end_date}}
    if status:
        query["status"] = status
    return list(collection.find(query).sort("date", 1))


def get_pending_events_for_chat(chat_id: str) -> List[dict]:
    collection = get_events_collection()
    return list(collection.find({"chat_id": chat_id, "status": "pending"}))


def get_all_active_events() -> List[dict]:
    collection = get_events_collection()
    return list(collection.find({"status": {"$in": ["pending", "confirmed"]}}))


def store_pending_cancellation(event_id: str, event_title: str, date: str, reason: str) -> str:
    collection = get_pending_confirmations_collection()
    doc = {
        "event_id": event_id,
        "event_title": event_title,
        "date": date,
        "reason": reason,
        "created_at": datetime.utcnow(),
    }
    result = collection.insert_one(doc)
    return str(result.inserted_id)


def get_all_pending_cancellations() -> List[dict]:
    collection = get_pending_confirmations_collection()
    return list(collection.find().sort("created_at", 1))


def delete_pending_cancellation(event_id: str) -> None:
    collection = get_pending_confirmations_collection()
    collection.delete_many({"event_id": event_id})
