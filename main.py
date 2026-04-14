import logging

import uvicorn

from config import WEB_HOST, WEB_PORT
from web.app import create_app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = create_app()

if __name__ == "__main__":
    logger.info("Launching WhatsApp Schedule Agent on %s:%s", WEB_HOST, WEB_PORT)
    uvicorn.run("main:app", host=WEB_HOST, port=WEB_PORT, reload=False)
