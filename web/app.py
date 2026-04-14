import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from database import setup_database, close_connection
from services import session_manager

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting WhatsApp Schedule Agent...")
    setup_database()
    session_manager.startup()
    logger.info("Startup complete.")
    yield
    logger.info("Shutting down...")
    session_manager.shutdown()
    close_connection()
    logger.info("Shutdown complete.")


def create_app() -> FastAPI:
    app = FastAPI(title="WhatsApp Schedule Agent", lifespan=lifespan)

    from web.routes import router
    app.include_router(router)

    return app
