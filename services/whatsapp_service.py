import logging
from typing import Union

from neonize.utils.jid import build_jid

from services.session_manager import get_client_for_user

logger = logging.getLogger(__name__)


def send_message(user_id: str, chat_jid: Union[str, object], text: str) -> bool:
    client = get_client_for_user(user_id)
    if client is None:
        logger.warning("No active client for user %s — cannot send", user_id)
        return False

    if isinstance(chat_jid, str):
        chat_jid = build_jid(chat_jid)

    try:
        client.send_message(chat_jid, text)
        logger.info("Message sent | user: %s | chat: %s", user_id, chat_jid)
        return True
    except Exception:
        logger.exception("Failed to send message | user: %s", user_id)
        return False
