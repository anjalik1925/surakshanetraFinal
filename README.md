# SurakshaNetra Backend

A standalone **FastAPI + MongoDB + WebSocket** reference backend for the
SurakshaNetra personal-safety app. It pairs with the Lovable frontend in the
parent project.

> Why a separate folder? The Lovable frontend runs on Cloudflare Workers
> (edge runtime) which cannot execute Python, PyTorch, or long-lived
> WebSocket servers. This backend is meant to run on any standard Python
> host (your laptop, a VM, Render, Fly.io, Railway, AWS, etc.) and the
> frontend connects to it over HTTPS + WSS.

## Features

- **REST API** — auth (JWT), emergency contacts, alert history, sessions.
- **WebSocket streaming** — `/ws/stream` receives multi-person skeleton
  frames and returns live risk analysis.
- **Hybrid SNN + LSTM inference stub** (`app/ml/model.py`) — drop-in
  PyTorch module with a clearly marked integration point for your
  pre-trained weights. A deterministic heuristic fallback is used if no
  weights are present, so the pipeline is demo-ready out of the box.
- **Feature computation** — Euclidean torso/hip distance, joint velocity
  motion intensity, sliding 50-frame window per person, interaction
  classification (conversation / approaching / aggressive).
- **Emergency logic** — risk score > 0.7 sustained across N frames
  auto-creates an `Alert` document, stores location, and fires a
  pluggable notifier (mock SMS / webhook).
- **MongoDB** via Motor (async) with 5 collections matching the spec:
  `users`, `emergency_contacts`, `sessions`, `interaction_events`,
  `alerts`.
- **Privacy** — only skeleton joint tensors are processed; no video ever
  touches the server or disk.

## Quick start

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then edit MONGO_URI / JWT_SECRET
uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000/docs` for the interactive OpenAPI UI.

## Project layout

```
backend/
├── app/
│   ├── main.py              # FastAPI app, CORS, routers, WS mount
│   ├── core/
│   │   ├── config.py        # Pydantic settings (env vars)
│   │   └── security.py      # JWT + password hashing
│   ├── db/
│   │   └── mongo.py         # Motor client + collection accessors
│   ├── models/
│   │   └── schemas.py       # Pydantic models for all 5 collections
│   ├── api/
│   │   ├── auth.py          # /auth/signup, /auth/login, /auth/me
│   │   ├── contacts.py      # /contacts CRUD
│   │   ├── history.py       # /history alerts + events
│   │   └── sessions.py      # /sessions start/stop
│   ├── services/
│   │   ├── features.py      # distance, motion, interaction
│   │   ├── tracker.py       # sliding window per session+person
│   │   ├── emergency.py     # SOS trigger + notifier
│   │   └── notifier.py      # pluggable SMS/webhook stub
│   ├── ml/
│   │   └── model.py         # SNN + LSTM module + inference wrapper
│   └── ws/
│       └── stream.py        # /ws/stream WebSocket handler
├── requirements.txt
└── .env.example
```

## WebSocket contract

Client → server (per frame):

```json
{
  "session_id": "abc123",
  "persons": [
    { "id": "victim",   "keypoints": [[x,y,z], ... 25 joints] },
    { "id": "attacker", "keypoints": [[x,y,z], ... 25 joints] }
  ],
  "timestamp": 1730000000000
}
```

Server → client (per frame):

```json
{
  "status": "Normal",
  "distance": 2.6,
  "motion": 30,
  "risk_score": 22,
  "confidence": 0.97,
  "interaction": "conversation",
  "persons": [
    { "id": "victim",   "role": "safe" },
    { "id": "attacker", "role": "monitor" }
  ],
  "alert_id": null
}
```

When the server auto-creates an SOS, `alert_id` is populated and
registered emergency contacts receive a notification via the configured
notifier.

## Plugging in your real SNN + LSTM weights

See `app/ml/model.py`. The `SNNLSTMClassifier.forward` method is the
integration point — replace the stubbed layers with your trained
architecture and load weights from `MODEL_WEIGHTS_PATH` in `.env`.
Input tensor shape is `[batch, T=50, 75]` (25 joints × 3 coords).

## Connecting from the Lovable frontend

In the frontend, set the backend URL (e.g. in a small config module) to
`https://your-backend.example.com` and open a WebSocket to
`wss://your-backend.example.com/ws/stream?token=<JWT>`. This repo keeps
the frontend decoupled so you can swap the backend host freely.