import logging

from pymongo import MongoClient, ASCENDING
from config import MONGODB_URI, MONGODB_DB_NAME

logger = logging.getLogger(__name__)

_client: MongoClient | None = None
_db = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(MONGODB_URI)
    return _client


def get_database():
    global _db
    if _db is None:
        _db = get_client()[MONGODB_DB_NAME]
    return _db


def get_events_collection():
    return get_database()["events"]


def get_pending_confirmations_collection():
    return get_database()["pending_confirmations"]


def setup_database() -> None:
    """Create collections and indexes on startup."""
    db = get_database()
    existing = db.list_collection_names()

    if "events" not in existing:
        db.create_collection("events")
        logger.info("Created collection: events")
    db["events"].create_index([("user_id", ASCENDING), ("status", ASCENDING)])
    db["events"].create_index([("user_id", ASCENDING), ("date", ASCENDING)])
    db["events"].create_index([("user_id", ASCENDING), ("chat_id", ASCENDING)])

    if "pending_confirmations" not in existing:
        db.create_collection("pending_confirmations")
        logger.info("Created collection: pending_confirmations")
    db["pending_confirmations"].create_index([("user_id", ASCENDING), ("event_id", ASCENDING)])
    db["pending_confirmations"].create_index([("user_id", ASCENDING), ("created_at", ASCENDING)])

    if "checkpoints" not in existing:
        db.create_collection("checkpoints")
        logger.info("Created collection: checkpoints")
    if "checkpoint_writes" not in existing:
        db.create_collection("checkpoint_writes")
        logger.info("Created collection: checkpoint_writes")

    if "users" not in existing:
        db.create_collection("users")
        logger.info("Created collection: users")
    db["users"].create_index([("user_id", ASCENDING)], unique=True)

    logger.info("Database setup complete — all collections and indexes ready.")


def close_connection():
    global _client, _db
    if _client:
        _client.close()
        _client = None
        _db = None
