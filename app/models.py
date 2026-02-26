from pydantic import BaseModel,Field
from typing import Optional, Dict,Any
from datetime import datetime

class NotificationEvent(BaseModel):
    user_id: str
    event_type: str
    message:Optional[str]=None
    title:Optional[str]=None
    source: str
    priority_hint: Optional[str] = "low"
    timestamp: datetime
    channel: str
    metadata: Optional[Dict[str, Any]] = {}
    dedupe_key: Optional[str] = None
    expires_at: Optional[datetime] = None

    def get_content(self)->str:
        """return the best avaiable content string for deduplication"""
        return self.title or self.message or ""