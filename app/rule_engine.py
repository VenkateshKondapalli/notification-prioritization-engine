import json
import os
from datetime import datetime

RULES_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "rules_config.json")

DEFAULT_RULES = {
    "priority_scores": {
        "critical": 80,
        "high": 50,
        "medium": 30,
        "low": 10
    },
    "channel_scores": {
        "sms": 10,
        "push": 5,
        "email": 0,
        "in-app": 0
    },
    "event_type_boosts": {
        "security_alert": 30,
        "payment_failed": 25,
        "otp": 30,
        "message": 10,
        "promotion": -20,
        "reminder": 5
    },
    "thresholds": {
        "now": 75,
        "later": 40
    }
}

_rules_cache = None

def load_rules()->dict:
    global _rules_cache
    try:
        with open(RULES_CONFIG_PATH, "r") as f:
            _rules_cache = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        _rules_cache = DEFAULT_RULES
    return _rules_cache

def reload_rules() -> dict:
    global _rules_cache
    _rules_cache = None
    return load_rules()

def get_rules() -> dict:
    if _rules_cache is None:
        load_rules()
    return _rules_cache

def apply_rules(event) -> tuple[int, dict]:
    rules = get_rules()
    breakdown = {}
    score = 0

    # ── Priority hint score 
    priority = (event.priority_hint or "low").lower()
    priority_score = rules["priority_scores"].get(priority, 10)
    breakdown["priority_score"] = priority_score
    score += priority_score

    # ── Channel bonus 
    channel = (event.channel or "").lower()
    channel_score = rules["channel_scores"].get(channel, 0)
    breakdown["channel_score"] = channel_score
    score += channel_score

    # ── Event type boost/penalty 
    event_type = (event.event_type or "").lower()
    type_boost = rules["event_type_boosts"].get(event_type, 0)
    breakdown["event_type_boost"] = type_boost
    score += type_boost

    breakdown["subtotal"] = score
    return score, breakdown

def get_thresholds()->dict:
    return get_rules().get("thresholds", DEFAULT_RULES["thresholds"])


