from datetime import datetime,timedelta,timezone
from app.database import SessionLocal
from app.audit import NotificationHistory

#max notifications per user per channel within a rolling window
FATIGUE_RULES = {
    "push":   {"window_minutes": 60,  "cap": 5,  "penalty": 40},
    "email":  {"window_minutes": 1440,"cap": 3,  "penalty": 30},  #24hours
    "sms":    {"window_minutes": 1440,"cap": 2,  "penalty": 50},
    "in-app": {"window_minutes": 30,  "cap": 10, "penalty": 20},
    "default":{"window_minutes": 60,  "cap": 5,  "penalty": 30},
}

def calculate_fatigue(event)->tuple[int,str]:
    db=SessionLocal()
    now = datetime.now(timezone.utc)
    channel=event.channel.lower()

    rules=FATIGUE_RULES.get(channel,FATIGUE_RULES["default"])
    window_start=now-timedelta(minutes=rules["window_minutes"])
    try:
        recent_count = db.query(NotificationHistory).filter(
            NotificationHistory.user_id == event.user_id,
            NotificationHistory.channel == channel,
            NotificationHistory.sent_at >= window_start
        ).count()

        if recent_count >= rules["cap"]:
            penalty = rules["penalty"]
            explanation = (
                f"User received {recent_count} {channel} notifications "
                f"in the last {rules['window_minutes']} minutes "
                f"(cap: {rules['cap']}). Fatigue penalty: -{penalty}"
            )
            return penalty, explanation

        return 0, f"Fatigue OK ({recent_count}/{rules['cap']} in window)"

    finally:
        db.close()

def record_sent(event):
    db=SessionLocal()
    try:
        record=NotificationHistory(
            user_id=event.user_id,
            channel=event.channel.lower(),
            event_type=event.event_type,
            sent_at=datetime.utcnow()
        )
        db.add(record)
        db.commit()
    finally:
        db.close()