import hashlib
from datetime import datetime, timedelta,timezone
from difflib import SequenceMatcher

from app.database import SessionLocal
from app.audit import DedupeRecord

# How long to remember a notification fingerprint
DEDUP_WINDOW = timedelta(minutes=5)

NEAR_DUPE_THRESHOLD=0.85

def _exact_fingerprint(event)->str:
    if event.dedupe_key:
        raw = f"{event.user_id}:{event.channel}:{event.dedupe_key}"
    else:
        content = event.get_content().strip().lower()
        raw = f"{event.user_id}:{event.channel}:{event.event_type}:{content}"
    return hashlib.sha256(raw.encode()).hexdigest()

def _text_similarity(a:str,b:str)->float:
    return SequenceMatcher(None,a.lower(),b.lower()).ratio()


def check_duplicate(event)->tuple[bool,str]:
    db=SessionLocal()
    now = datetime.now(timezone.utc)
    content=event.get_content()

    try:
        db.query(DedupeRecord).filter(DedupeRecord.expires_at<now).delete()
        db.commit()
        fingerprint= _exact_fingerprint(event)
        existing = db.query(DedupeRecord).filter(
            DedupeRecord.fingerprint == fingerprint
        ).first()

        if existing:
            return True,"Exact duplicate within 5-minute window"
        
        recent_record=db.query(DedupeRecord).filter(
            DedupeRecord.user_id==event.user_id,
            DedupeRecord.expires_at>now
        ).all()

        for record in recent_record:
            pass
        new_record=DedupeRecord(
            fingerprint=fingerprint,
            user_id=event.user_id,
            created_at=now,
            expires_at=now+DEDUP_WINDOW
        )
        db.add(new_record)
        db.commit()
        return False,""
    finally:
        db.close()

def is_near_duplicate(new_content: str, existing_content: str) -> bool:
    return _text_similarity(new_content,existing_content)>=NEAR_DUPE_THRESHOLD