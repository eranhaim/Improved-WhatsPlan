from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class UserSession(BaseModel):
    user_id: str
    phone: str
    status: str = "disconnected"
    connected_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
