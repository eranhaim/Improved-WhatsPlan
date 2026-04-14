import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "whatsapp_schedule")
NEONIZE_DB_PATH = os.getenv("NEONIZE_DB_PATH", "neonize_sessions.db")
FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "faiss_index")
WEB_HOST = os.getenv("WEB_HOST", "0.0.0.0")
WEB_PORT = int(os.getenv("WEB_PORT", "8000"))
