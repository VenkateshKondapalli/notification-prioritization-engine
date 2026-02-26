from sqlalchemy import Column, Integer, String, DateTime, JSON,Float
from datetime import datetime,timezone
from app.database import Base


class AuditLog(Base):
    """strores one record per notification decison with full explaination used for  explainability, debugging, and compliance audits."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String, index=True)
    user_id = Column(String)
    event_type=Column(String)
    channel=Column(String)
    decision = Column(String)
    reason = Column(String)
    explanation = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

class NotificationHistory(Base):
    __tablename__="notification_history"
    id=Column(Integer,primary_key=True,index=True)
    user_id=Column(String,index=True)
    channel=Column(String)
    sent_at=Column(DateTime,default=datetime.utcnow,index=True)
    event_type=Column(String)

class DedupeRecord(Base):
    __tablename__="dedupe_records"
    id=Column(Integer,primary_key=True,index=True)
    fingerprint = Column(String, index=True, unique=True)
    user_id=Column(String)
    created_at=Column(DateTime,default=datetime.utcnow)
    expires_at = Column(DateTime, index=True)