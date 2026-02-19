import logging

from whatsapp_api_client_python import API

from config import GREENAPI_ID_INSTANCE, GREENAPI_API_TOKEN

logger = logging.getLogger(__name__)

_greenapi: API.GreenAPI | None = None


def get_greenapi() -> API.GreenAPI:
    global _greenapi
    if _greenapi is None:
        _greenapi = API.GreenAPI(GREENAPI_ID_INSTANCE, GREENAPI_API_TOKEN)
    return _greenapi


def test_connection() -> bool:
    """Check the GreenAPI instance state and log the result.

    Returns True if the instance is authorized and ready.
    """
    api = get_greenapi()
    try:
        response = api.account.getStateInstance()
        logger.info(
            "GreenAPI connection test | HTTP %s | data: %s",
            response.code,
            response.data,
        )
        if response.code != 200:
            logger.error(
                "GreenAPI returned HTTP %s — check your GREENAPI_ID_INSTANCE "
                "and GREENAPI_API_TOKEN in .env",
                response.code,
            )
            return False

        state = (response.data or {}).get("stateInstance", "unknown")
        if state != "authorized":
            logger.warning(
                "GreenAPI instance state is '%s' (expected 'authorized'). "
                "Open the GreenAPI console and scan the QR code to authorize.",
                state,
            )
            return False

        logger.info("GreenAPI instance is authorized and ready.")
        return True

    except Exception:
        logger.exception("GreenAPI connection test failed with an exception")
        return False


def send_message(chat_id: str, message: str) -> dict:
    api = get_greenapi()
    response = api.sending.sendMessage(chat_id, message)
    logger.info("Message sent to %s", chat_id)
    return response.data


def start_receiving(handler_func):
    """Start polling for notifications. Blocks indefinitely.

    handler_func(type_webhook: str, body: dict) -> None
    """
    api = get_greenapi()
    logger.info("Starting GreenAPI notification polling...")
    api.webhooks.startReceivingNotifications(handler_func)
