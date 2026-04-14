import os
import logging
from typing import List, Optional

from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from config import FAISS_INDEX_PATH, OPENAI_API_KEY

logger = logging.getLogger(__name__)

_embeddings = OpenAIEmbeddings(api_key=OPENAI_API_KEY)

_vectorstores: dict[str, FAISS] = {}


def _user_index_path(user_id: str) -> str:
    return os.path.join(FAISS_INDEX_PATH, user_id)


def _event_to_document(event: dict) -> Document:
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


def rebuild_vectorstore(user_id: str, events: List[dict]) -> FAISS:
    """Full rebuild: embed all active events and create a fresh per-user FAISS index."""
    if not events:
        vs = FAISS.from_texts(
            ["No events scheduled yet."],
            _embeddings,
            metadatas=[{"event_id": "placeholder"}],
        )
    else:
        documents = [_event_to_document(e) for e in events]
        vs = FAISS.from_documents(documents, _embeddings)

    path = _user_index_path(user_id)
    os.makedirs(path, exist_ok=True)
    vs.save_local(path)
    _vectorstores[user_id] = vs
    logger.info("FAISS vectorstore rebuilt for user %s with %d events", user_id, len(events))
    return vs


def load_vectorstore(user_id: str) -> Optional[FAISS]:
    path = _user_index_path(user_id)
    index_file = os.path.join(path, "index.faiss")
    if os.path.exists(index_file):
        vs = FAISS.load_local(path, _embeddings, allow_dangerous_deserialization=True)
        _vectorstores[user_id] = vs
        logger.info("FAISS vectorstore loaded for user %s", user_id)
        return vs
    return None


def get_vectorstore(user_id: str) -> Optional[FAISS]:
    vs = _vectorstores.get(user_id)
    if vs is None:
        vs = load_vectorstore(user_id)
    return vs


def search(user_id: str, query: str, k: int = 5) -> List[Document]:
    vs = get_vectorstore(user_id)
    if vs is None:
        return []
    results = vs.similarity_search(query, k=k)
    return [r for r in results if r.metadata.get("event_id") != "placeholder"]
