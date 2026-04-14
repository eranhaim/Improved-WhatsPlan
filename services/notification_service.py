import logging

from services.whatsapp_service import send_message

logger = logging.getLogger(__name__)

BOT_PREFIX = "\U0001f916 "


def notify_user(user_id: str, message: str) -> bool:
    prefixed = f"{BOT_PREFIX}{message}"
    return send_message(user_id, user_id, prefixed)
