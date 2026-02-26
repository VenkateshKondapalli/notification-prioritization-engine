# 🔔 Notification Prioritization Engine

An AI-native system that decides what to do with every incoming notification — send it **NOW**, schedule it for **LATER**, or suppress it **NEVER**.

Built for **Cyepro Solutions** — Round 1 AI-Native Solution Crafting Test.

---

## How It Works

Every notification passes through a simple pipeline:

```
Incoming Event
      ↓
1. Expired?       → NEVER
2. Critical?      → NOW  (skip everything else)
3. Duplicate?     → NEVER
4. Score it       → rule score + AI score - fatigue penalty
5. Classify       → ≥75 = NOW  |  40–74 = LATER  |  <40 = NEVER
6. Log decision   → saved to DB with full explanation
```

---

## Project Structure

```
├── app/
│   ├── main.py             # API endpoints
│   ├── models.py           # Input schema
│   ├── decision_engine.py  # Core pipeline
│   ├── rule_engine.py      # Scoring rules (loaded from JSON)
│   ├── ai_scorer.py        # AI scoring with fallback
│   ├── dedupe.py           # Duplicate detection
│   ├── fatigue.py          # Alert fatigue tracking
│   ├── audit.py            # Database models
│   └── database.py         # DB setup
├── rules_config.json       # Edit scoring rules here (no redeploy needed)
├── requirements.txt
└── README.md
```

---

## API Endpoints

| Method | Endpoint | What it does |
|--------|----------|--------------|
| `POST` | `/notifications` | Submit a notification → get NOW / LATER / NEVER |
| `GET` | `/audit/{event_id}` | See why a specific notification was sent or blocked |
| `GET` | `/audit/user/{user_id}` | See recent decisions for a user |
| `POST` | `/admin/reload-rules` | Reload scoring rules without restarting the server |
| `GET` | `/health` | Check if the service is running |

### Example Request

```bash
curl -X POST http://localhost:8000/notifications \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_42",
    "event_type": "security_alert",
    "title": "New login from unknown device",
    "source": "auth-service",
    "priority_hint": "high",
    "timestamp": "2024-02-25T10:00:00Z",
    "channel": "push"
  }'
```

### Example Response

```json
{
  "event_id": "a3f2c1d4-...",
  "decision": "NOW",
  "reason": "High priority score (85 ≥ 75)",
  "explanation": {
    "rule_score": 75,
    "ai_score": 10,
    "fatigue_penalty": 0,
    "final_score": 85
  }
}
```

---

## Scoring Rules

Rules live in `rules_config.json` and can be changed anytime — just edit the file and call `POST /admin/reload-rules`. No redeployment needed.

```json
{
  "priority_scores":   { "critical": 80, "high": 50, "medium": 30, "low": 10 },
  "channel_scores":    { "sms": 10, "push": 5, "email": 0 },
  "event_type_boosts": { "security_alert": 30, "otp": 30, "promotion": -20 },
  "thresholds":        { "now": 75, "later": 40 }
}
```

---

## Key Features

**Duplicate prevention** — Notifications are fingerprinted with SHA-256. If the same notification arrives within 5 minutes, it's suppressed. Near-duplicates (≥85% similar text) are also caught.

**Alert fatigue** — Tracks how many notifications each user receives per channel. Once they hit the cap, a score penalty kicks in to slow down low-priority messages.

| Channel | Window | Cap | Penalty |
|---------|--------|-----|---------|
| SMS     | 24 hrs | 2   | -50     |
| Push    | 1 hr   | 5   | -40     |
| Email   | 24 hrs | 3   | -30     |
| In-app  | 30 min | 10  | -20     |

**AI fallback** — If the AI scorer is slow or unavailable, it returns a neutral score of 0 and the pipeline continues normally. Nothing blocks or crashes.

**Full audit trail** — Every decision is logged with the complete score breakdown, so you can always explain why a notification was sent, delayed, or suppressed.

---

## Getting Started

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs available at **http://localhost:8000/docs**

---

## Tools Used

- **Claude (Anthropic)** — helped with code review, architecture improvements, and this README
- All design decisions and logic were written and verified manually