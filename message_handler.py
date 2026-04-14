from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from neonize.events import MessageEv

from agent.scheduler_agent import process_message
from services.whatsapp_service import send_message

if TYPE_CHECKING:
    from neonize.client import NewClient

logger = logging.getLogger(__name__)

BOT_PREFIX = "\U0001f916 "


def handle_neonize_message(
    user_id: str, client: NewClient, event: MessageEv
) -> None:
    info = event.Info

    if info.MessageSource.IsGroup:
        return

    msg = event.Message
    text = msg.conversation or ""
    if not text and msg.extendedTextMessage:
        text = msg.extendedTextMessage.text or ""
    if not text.strip():
        return

    if text.startswith(BOT_PREFIX):
        return

    is_from_me = info.MessageSource.IsFromMe
    sender_jid = info.MessageSource.Sender
    chat_jid = info.MessageSource.Chat

    direction = "outgoing" if is_from_me else "incoming"
    chat_id = str(chat_jid.User)
    sender = str(sender_jid.User)

    is_self_chat = chat_id == user_id

    chat_label = "SELF-CHAT" if is_self_chat else f"chat {chat_id}"
    logger.info("=" * 60)
    logger.info(
        "NEW MESSAGE | user: %s | %s | direction: %s | sender: %s",
        user_id, chat_label, direction, sender,
    )
    logger.info("Message text: %s", text)
    logger.info("=" * 60)

    try:
        result = process_message(user_id, chat_id, sender, direction, text)
    except Exception:
        logger.exception("Agent error for user %s, chat %s", user_id, chat_id)
        return

    if is_self_chat and direction == "outgoing" and result not in ("ERROR", ""):
        send_message(user_id, chat_jid, f"{BOT_PREFIX}{result}")
