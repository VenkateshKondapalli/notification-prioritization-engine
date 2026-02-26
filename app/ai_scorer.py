import time
import logging

logger=logging.getLogger(__name__)

AI_TIMEOUT_SECONDS=2.0

AI_FALLBACK_SCORE=0

def _call_ai_model(event)->int:
    score=0
    content=(event.get_content() or "").lower()
    
    urgency_keywords = ["urgent", "failed", "error", "critical", "immediately", "otp", "verify"]
    low_value_keywords = ["sale", "offer", "discount", "newsletter", "unsubscribe"]

    for kw in urgency_keywords:
        if kw in content:
            score+=10
            break

    for kw in low_value_keywords:
        if kw in content:
            score-=15
            break
    
    return score

def get_ai_score(event)->tuple[int,bool]:
    start=time.time()
    try:
        score=_call_ai_model(event)
        elapsed=time.time()-start

        if elapsed > AI_TIMEOUT_SECONDS:
            logger.warning(
                f"AI scorer exceeded timeout ({elapsed:.2f}s) for user={event.user_id}. "
                f"Using fallback score={AI_FALLBACK_SCORE}"
            )
            return AI_FALLBACK_SCORE, True

        return score, False

    except Exception as e:
        logger.error(f"AI scorer failed for user={event.user_id}: {e}. Using fallback.")
        return AI_FALLBACK_SCORE, True