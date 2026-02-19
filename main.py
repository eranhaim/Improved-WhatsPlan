import logging

from database import setup_database
from services.greenapi_service import start_receiving, test_connection
from services.event_service import get_all_active_events
from agent.vectorstore import rebuild_vectorstore, load_vectorstore
from message_handler import handle_notification

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def initialize():
    logger.info("Initializing WhatsApp Schedule Agent...")

    setup_database()
    test_connection()

    vs = load_vectorstore()
    if vs is None:
        logger.info("No FAISS index found — rebuilding from MongoDB...")
        events = get_all_active_events()
        rebuild_vectorstore(events)
    else:
        logger.info("FAISS index loaded from disk.")

    logger.info("Initialization complete.")


def main():
    initialize()
    logger.info("Starting to receive WhatsApp notifications...")
    start_receiving(handle_notification)


if __name__ == "__main__":
    main()
