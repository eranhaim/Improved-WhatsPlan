from __future__ import annotations

import base64
import logging
import os
import queue
import threading
from datetime import datetime
from io import BytesIO
from typing import TYPE_CHECKING, Optional
from uuid import uuid4

import segno
from neonize.client import ClientFactory, NewClient
from neonize.events import ConnectedEv, MessageEv, PairStatusEv

from config import NEONIZE_DB_PATH
from database import get_database

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

SESSIONS_DIR = "sessions"

_factory: Optional[ClientFactory] = None
_active_clients: dict[str, NewClient] = {}
_qr_queues: dict[str, queue.Queue] = {}
_uuid_to_user: dict[str, str] = {}


def _get_factory() -> ClientFactory:
    global _factory
    if _factory is None:
        os.makedirs(SESSIONS_DIR, exist_ok=True)
        db_path = os.path.join(SESSIONS_DIR, NEONIZE_DB_PATH)
        _factory = ClientFactory(db_path)
        _register_factory_events(_factory)
    return _factory


def get_client_for_user(user_id: str) -> Optional[NewClient]:
    return _active_clients.get(user_id)


def _users_collection():
    return get_database()["users"]


def _update_user_status(user_id: str, phone: str, status: str):
    col = _users_collection()
    now = datetime.utcnow()
    update = {
        "$set": {"phone": phone, "status": status, "updated_at": now},
        "$setOnInsert": {"created_at": now},
    }
    if status == "connected":
        update["$set"]["connected_at"] = now
    else:
        update["$set"]["connected_at"] = None
    col.update_one({"user_id": user_id}, update, upsert=True)


def get_all_sessions() -> list[dict]:
    return list(_users_collection().find({}, {"_id": 0}).sort("created_at", -1))


def _qr_bytes_to_base64_png(qr_data: bytes) -> str:
    buf = BytesIO()
    segno.make(qr_data.decode("utf-8")).save(buf, kind="png", scale=8, border=2)
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{b64}"


def _register_factory_events(factory: ClientFactory):
    """Register shared event handlers on the factory (apply to all clients)."""
    from message_handler import handle_neonize_message

    @factory.event(ConnectedEv)
    def on_connected(client: NewClient, ev: ConnectedEv):
        uuid_key = client.uuid.decode()
        try:
            me = client.get_me()
            user_id = me.JID.User
        except Exception:
            user_id = uuid_key
            logger.warning("Could not resolve JID for client %s", uuid_key)

        _active_clients[user_id] = client
        _uuid_to_user[uuid_key] = user_id
        _update_user_status(user_id, user_id, "connected")
        logger.info("Session connected | user: %s", user_id)

        q = _qr_queues.get(uuid_key)
        if q is not None:
            q.put("CONNECTED")

    @factory.event(PairStatusEv)
    def on_pair_status(client: NewClient, ev: PairStatusEv):
        uuid_key = client.uuid.decode()
        try:
            user_id = ev.ID.User
            _active_clients[user_id] = client
            _uuid_to_user[uuid_key] = user_id
            logger.info("Paired | client %s -> user %s", uuid_key, user_id)
        except Exception:
            logger.exception("Error in PairStatusEv for client %s", uuid_key)

    @factory.event(MessageEv)
    def on_message(client: NewClient, ev: MessageEv):
        uuid_key = client.uuid.decode()
        user_id = _uuid_to_user.get(uuid_key)
        if not user_id:
            logger.warning("Message on client %s but user unknown", uuid_key)
            return
        try:
            handle_neonize_message(user_id, client, ev)
        except Exception:
            logger.exception("Error handling message for user %s", user_id)


def startup():
    """Reconnect all existing sessions on startup."""
    factory = _get_factory()
    devices = factory.get_all_devices()
    logger.info("Found %d existing device(s) in Neonize DB", len(devices))

    for device in devices:
        client = factory.new_client(jid=device.JID)
        uuid_key = client.uuid.decode()

        @client.qr
        def _noop_qr(c: NewClient, qr_data: bytes):
            pass

    if devices:
        factory.run()
        logger.info("Reconnecting %d session(s) in background threads", len(devices))
    else:
        logger.info("No existing sessions to reconnect")


def shutdown():
    col = _users_collection()
    col.update_many({}, {"$set": {"status": "disconnected", "connected_at": None}})
    for uid, client in list(_active_clients.items()):
        try:
            client.disconnect()
        except Exception:
            pass
    _active_clients.clear()
    _uuid_to_user.clear()
    logger.info("All sessions disconnected")


def create_session() -> str:
    """Create a new Neonize session. Returns session_id for QR tracking."""
    factory = _get_factory()
    session_id = uuid4().hex[:12]
    _qr_queues[session_id] = queue.Queue(maxsize=5)

    client = factory.new_client(uuid=session_id)

    @client.qr
    def on_qr(c: NewClient, qr_data: bytes):
        q = _qr_queues.get(session_id)
        if q is None:
            return
        try:
            data_uri = _qr_bytes_to_base64_png(qr_data)
            q.put_nowait(data_uri)
        except queue.Full:
            logger.warning("QR queue full for session %s", session_id)
        except Exception:
            logger.exception("Error generating QR for session %s", session_id)

    threading.Thread(
        target=client.connect, daemon=True, name=f"neonize-{session_id}"
    ).start()
    return session_id


def get_qr_queue(session_id: str) -> Optional[queue.Queue]:
    return _qr_queues.get(session_id)


def cleanup_qr_queue(session_id: str):
    _qr_queues.pop(session_id, None)


def disconnect_session(user_id: str) -> bool:
    client = _active_clients.pop(user_id, None)
    if client is None:
        return False
    try:
        client.logout()
    except Exception:
        logger.exception("Error disconnecting user %s", user_id)
    _update_user_status(user_id, user_id, "disconnected")

    uuids_to_remove = [k for k, v in _uuid_to_user.items() if v == user_id]
    for k in uuids_to_remove:
        _uuid_to_user.pop(k, None)

    logger.info("Session disconnected | user: %s", user_id)
    return True
