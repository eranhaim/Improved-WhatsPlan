import os
import logging
from typing import List, Optional

from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from config import FAISS_INDEX_PATH, OPENAI_API_KEY

logger = logging.getLogger(__name__)

_embeddings = OpenAIEmbeddings(api_key=OPENAI_API_KEY)
_vectorstore: Optional[FAISS] = None


def _event_to_document(event: dict) -> Document:
    """Convert a MongoDB event dict into a LangChain Document for embedding."""
    parts = [event.get("title", "Untitled Event")]
    if event.get("description"):
        parts.append(f"Description: {event['description']}")
    parts.append(f"Date: {event['date']}")
    if event.get("time"):
        parts.append(f"Time: {event['time']}")
    if event.get("participants"):
        parts.append(f"Participants: {', '.join(event['participants'])}")
    parts.append(f"Status: {event['status']}")

    return Document(
        page_content=" | ".join(parts),
        metadata={
            "event_id": str(event["_id"]),
            "title": event.get("title", ""),
            "date": event.get("date", ""),
            "time": event.get("time", ""),
            "status": event.get("status", ""),
            "chat_id": event.get("chat_id", ""),
        },
    )


def rebuild_vectorstore(events: List[dict]) -> FAISS:
    """Full rebuild: embed all active events and create a fresh FAISS index."""
    global _vectorstore

    if not events:
        _vectorstore = FAISS.from_texts(
            ["No events scheduled yet."],
            _embeddings,
            metadatas=[{"event_id": "placeholder"}],
        )
    else:
        documents = [_event_to_document(e) for e in events]
        _vectorstore = FAISS.from_documents(documents, _embeddings)

    os.makedirs(FAISS_INDEX_PATH, exist_ok=True)
    _vectorstore.save_local(FAISS_INDEX_PATH)
    logger.info("FAISS vectorstore rebuilt with %d events", len(events))
    return _vectorstore


def load_vectorstore() -> Optional[FAISS]:
    """Load an existing FAISS index from disk into memory."""
    global _vectorstore
    index_file = os.path.join(FAISS_INDEX_PATH, "index.faiss")
    if os.path.exists(index_file):
        _vectorstore = FAISS.load_local(
            FAISS_INDEX_PATH, _embeddings, allow_dangerous_deserialization=True
        )
        logger.info("FAISS vectorstore loaded from disk")
        return _vectorstore
    return None


def get_vectorstore() -> Optional[FAISS]:
    """Return the in-memory FAISS instance, loading from disk if needed."""
    global _vectorstore
    if _vectorstore is None:
        load_vectorstore()
    return _vectorstore


def search(query: str, k: int = 5) -> List[Document]:
    """Semantic similarity search over the event knowledge base."""
    vs = get_vectorstore()
    if vs is None:
        return []
    results = vs.similarity_search(query, k=k)
    return [r for r in results if r.metadata.get("event_id") != "placeholder"]
