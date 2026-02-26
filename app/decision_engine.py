from datetime import datetime,timezone
import uuid
import logging

from app.rule_engine import apply_rules,get_thresholds
from app.dedupe import check_duplicate
from app.fatigue import calculate_fatigue,record_sent
from app.ai_scorer import get_ai_score
from app.database import SessionLocal
from app.audit import AuditLog

logger=logging.getLogger(__name__)

def process_notification(event)->dict:

    event_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    decision = None
    reason = None
    explanation = {"pipeline": []}

    def log_step(step: str, note: str):
        explanation["pipeline"].append({"step": step, "note": note})
    
    if event.expires_at and event.expires_at < now:
        decision = "NEVER"
        reason = "Notification has already expired"
        log_step("expiry_check", f"expires_at={event.expires_at} < now={now}")
    elif (event.priority_hint or "").lower() == "critical":
        decision = "NOW"
        reason = "Critical priority — immediate delivery override"
        log_step("critical_override", "priority_hint=critical bypasses all scoring")
        record_sent(event)
    else:
        is_dupe, dupe_reason = check_duplicate(event)
        log_step("deduplication", dupe_reason or "No duplicate found")

        if is_dupe:
            decision = "NEVER"
            reason = dupe_reason
        
        else:
            rule_score, rule_breakdown = apply_rules(event)
            log_step("rule_scoring", f"rule_score={rule_score}, breakdown={rule_breakdown}")

            fatigue_penalty, fatigue_note = calculate_fatigue(event)
            log_step("fatigue", fatigue_note)

            ai_score, used_fallback = get_ai_score(event)
            log_step(
                "ai_scoring",
                f"ai_score={ai_score}" + (" [FALLBACK - AI unavailable]" if used_fallback else "")
            )

            final_score = rule_score + ai_score - fatigue_penalty
            thresholds = get_thresholds()

            explanation.update({
                "rule_score": rule_score,
                "rule_breakdown": rule_breakdown,
                "ai_score": ai_score,
                "ai_fallback_used": used_fallback,
                "fatigue_penalty": fatigue_penalty,
                "final_score": final_score,
                "thresholds": thresholds
            })

            if final_score >= thresholds["now"]:
                decision = "NOW"
                reason = f"High priority score ({final_score} ≥ {thresholds['now']})"
                record_sent(event)   # track for future fatigue checks
            elif final_score >= thresholds["later"]:
                decision = "LATER"
                reason = f"Medium priority score ({final_score} ≥ {thresholds['later']}), deferred"
            else:
                decision = "NEVER"
                reason = f"Low priority score ({final_score} < {thresholds['later']}), suppressed"

            log_step("classification", reason)
    _write_audit_log(event_id, event, decision, reason, explanation)
    return {
        "event_id": event_id,
        "decision": decision,
        "reason": reason,
        "explanation": explanation
    }


def _write_audit_log(event_id, event, decision, reason, explanation):
    db = SessionLocal()
    try:
        audit_entry = AuditLog(
            event_id=event_id,
            user_id=event.user_id,
            event_type=event.event_type,
            channel=event.channel,
            decision=decision,
            reason=reason,
            explanation=explanation
        )
        db.add(audit_entry)
        db.commit()
    except Exception as e:
        logger.error(f"Failed to write audit log for event_id={event_id}: {e}")
    finally:
        db.close()