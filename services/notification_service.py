from config import USER_PHONE_NUMBER
from services.greenapi_service import send_message

BOT_PREFIX = "\U0001f916 "


def get_self_chat_id() -> str:
    return f"{USER_PHONE_NUMBER}@c.us"


def notify_user(message: str) -> dict:
    chat_id = get_self_chat_id()
    prefixed = f"{BOT_PREFIX}{message}"
    return send_message(chat_id, prefixed)
