from fastapi import FastAPI, Depends,Query
from sqlalchemy.orm import Session
from typing import List,Optional

from app.models import NotificationEvent
from app.decision_engine import process_notification
from app.database import engine, Base, SessionLocal
from app.audit import AuditLog
from app.rule_engine import reload_rules,get_rules


# Create DB tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Notification Prioritization Engine",
    description="AI-native system that classifies notification events as NOW / LATER / NEVER",
    version="1.0.0"
)


# 🔹 Dependency for DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# 🔹 Submit Notification
@app.post("/notifications",summary="Submit a notification event for classification")
def receive_notification(event: NotificationEvent):
    return process_notification(event)


# 🔹 Fetch Audit Log
@app.get("/audit/{event_id}", summary="Get decision details for a specific event")
def get_audit(event_id: str, db: Session = Depends(get_db)):

    record = db.query(AuditLog).filter(AuditLog.event_id == event_id).first()

    if not record:
        return {"error": f"No audit record found for event_id={event_id}"}

    return {
        "event_id": record.event_id,
        "user_id": record.user_id,
        "event_type": record.event_type,
        "channel": record.channel,
        "decision": record.decision,
        "reason": record.reason,
        "explanation": record.explanation,
        "created_at": record.created_at
    }


@app.get("/audit/user/{user_id}", summary="Get recent notification decisions for a user")
def get_user_audit(
    user_id:str,
    limit:int= Query(default=20,le=100),
    decision_filter: Optional[str] = Query(default=None, description="Filter by: NOW / LATER / NEVER"),
    db: Session = Depends(get_db)
):
    query = db.query(AuditLog).filter(AuditLog.user_id == user_id)
    if decision_filter:
        query = query.filter(AuditLog.decision == decision_filter.upper())

    records = query.order_by(AuditLog.created_at.desc()).limit(limit).all()

    return {
        "user_id": user_id,
        "total": len(records),
        "records": [
            {
                "event_id": r.event_id,
                "event_type": r.event_type,
                "channel": r.channel,
                "decision": r.decision,
                "reason": r.reason,
                "created_at": r.created_at
            }
            for r in records
        ]
    }


@app.post("/admin/reload-rules", summary="Reload rules_config.json without redeployment")
def reload_rules_endpoint():
    rules = reload_rules()
    return {
        "status": "Rules reloaded successfully",
        "active_rules": rules
    }

# 🔹 Health Check Endpoint
@app.get("/health", summary="Service health check")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(__import__("sqlalchemy").text("SELECT 1"))
        db_status = "ok"
    except Exception:
        db_status = "error"

    return {
        "status": "ok",
        "service": "Notification Prioritization Engine",
        "database": db_status,
        "active_rules_loaded": get_rules() is not None
    }
