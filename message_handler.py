import logging

from config import USER_PHONE_NUMBER
from agent.scheduler_agent import process_message
from services.greenapi_service import send_message
from services.notification_service import BOT_PREFIX

logger = logging.getLogger(__name__)


def _is_group_chat(chat_id: str) -> bool:
    return chat_id.endswith("@g.us")


def _get_self_chat_id() -> str:
    return f"{USER_PHONE_NUMBER}@c.us"


def handle_notification(type_webhook: str, body: dict) -> None:
    """GreenAPI notification callback.

    Only processes text messages from personal chats.
    Skips API-sent messages to avoid feedback loops.
    """
    logger.info("RAW NOTIFICATION received | typeWebhook: %s", type_webhook)

    if type_webhook not in (
        "incomingMessageReceived",
        "outgoingMessageReceived",
    ):
        logger.info("SKIPPED | typeWebhook '%s' is not a message type we handle", type_webhook)
        return

    try:
        sender_data = body.get("senderData", {})
        message_data = body.get("messageData", {})

        chat_id = sender_data.get("chatId", "")
        sender = sender_data.get("sender", "")

        if _is_group_chat(chat_id):
            logger.info("SKIPPED | group chat: %s", chat_id)
            return

        msg_type = message_data.get("typeMessage", "")
        logger.info(
            "MESSAGE TYPE: %s | chat: %s | sender: %s",
            msg_type, chat_id, sender,
        )

        text = ""
        if msg_type == "textMessage":
            text = message_data.get("textMessageData", {}).get(
                "textMessage", ""
            )
        elif msg_type == "extendedTextMessage":
            text = message_data.get("extendedTextMessageData", {}).get(
                "text", ""
            )
        else:
            logger.info(
                "SKIPPED | unsupported message type '%s' (only textMessage and "
                "extendedTextMessage are handled)", msg_type,
            )
            return

        if not text.strip():
            logger.info("SKIPPED | empty message text")
            return

        direction = (
            "outgoing" if type_webhook.startswith("outgoing") else "incoming"
        )
        is_self_chat = chat_id == _get_self_chat_id()
        chat_label = "SELF-CHAT" if is_self_chat else f"chat {chat_id}"

        logger.info("=" * 60)
        logger.info(
            "NEW MESSAGE | %s | direction: %s | sender: %s",
            chat_label,
            direction,
            sender,
        )
        logger.info("Message text: %s", text)
        logger.info("=" * 60)

        result = process_message(chat_id, sender, direction, text)

        if is_self_chat and direction == "outgoing" and result not in ("ERROR", ""):
            send_message(chat_id, f"{BOT_PREFIX}{result}")

    except Exception:
        logger.exception("Error handling notification")
