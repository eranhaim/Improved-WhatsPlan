from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
from datetime import datetime


class EventStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class Event(BaseModel):
    user_id: str
    title: str
    description: Optional[str] = None
    date: str
    time: Optional[str] = None
    chat_id: str
    participants: List[str] = Field(default_factory=list)
    proposed_by: str
    status: EventStatus = EventStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def to_document_text(self) -> str:
        """Convert event to a text representation for FAISS embedding."""
        parts = [self.title]
        if self.description:
            parts.append(f"Description: {self.description}")
        parts.append(f"Date: {self.date}")
        if self.time:
            parts.append(f"Time: {self.time}")
        if self.participants:
            parts.append(f"Participants: {', '.join(self.participants)}")
        parts.append(f"Status: {self.status.value}")
        return " | ".join(parts)
