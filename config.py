import os
from dotenv import load_dotenv

load_dotenv()

GREENAPI_ID_INSTANCE = os.getenv("GREENAPI_ID_INSTANCE")
GREENAPI_API_TOKEN = os.getenv("GREENAPI_API_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "whatsapp_schedule")
USER_PHONE_NUMBER = os.getenv("USER_PHONE_NUMBER")
FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "faiss_index")
