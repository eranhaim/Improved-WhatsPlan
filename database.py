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
    """Create collections and indexes on startup.

    MongoDB only materializes a database when the first write occurs.
    Creating indexes forces the collections (and the database) to exist
    immediately, making it visible in Atlas right away.
    """
    db = get_database()
    existing = db.list_collection_names()

    if "events" not in existing:
        db.create_collection("events")
        logger.info("Created collection: events")
    db["events"].create_index([("status", ASCENDING)])
    db["events"].create_index([("date", ASCENDING)])
    db["events"].create_index([("chat_id", ASCENDING)])

    if "pending_confirmations" not in existing:
        db.create_collection("pending_confirmations")
        logger.info("Created collection: pending_confirmations")
    db["pending_confirmations"].create_index([("event_id", ASCENDING)])
    db["pending_confirmations"].create_index([("created_at", ASCENDING)])

    # LangGraph MongoDBSaver uses these two collections for checkpointing.
    if "checkpoints" not in existing:
        db.create_collection("checkpoints")
        logger.info("Created collection: checkpoints")
    if "checkpoint_writes" not in existing:
        db.create_collection("checkpoint_writes")
        logger.info("Created collection: checkpoint_writes")

    logger.info("Database setup complete — all collections and indexes ready.")


def close_connection():
    global _client, _db
    if _client:
        _client.close()
        _client = None
        _db = None
