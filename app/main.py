"""FastAPI entry point for SurakshaNetra backend."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, contacts, history, sessions, ml   # ✅ include ml here
from app.core.config import get_settings
from app.db.mongo import ensure_indexes
from app.ws import stream

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        await ensure_indexes()
    except Exception as exc:  # pragma: no cover
        print(f"[startup] could not create indexes: {exc}")
    yield


# ✅ CREATE APP FIRST
app = FastAPI(
    title="SurakshaNetra Backend",
    version="1.0.0",
    description=(
        "Real-time 360° multi-person safety monitoring. Skeleton-only "
        "(privacy-preserving) streaming analysis with SNN+LSTM inference."
    ),
    lifespan=lifespan,
)


# ✅ MIDDLEWARE


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # ✅ allow frontend
    allow_credentials=True,
    allow_methods=["*"],   # ✅ allow OPTIONS
    allow_headers=["*"],   # ✅ allow headers
)


# ✅ ROUTERS (AFTER app is created)
app.include_router(auth.router)
app.include_router(contacts.router)
app.include_router(history.router)
app.include_router(sessions.router)
app.include_router(stream.router)
app.include_router(ml.router)   # ✅ NOW CORRECT


# ✅ ROOT
@app.get("/")
async def root():
    return {"service": "surakshanetra-backend", "status": "ok"}


# ✅ HEALTH
@app.get("/healthz")
async def healthz():
    return {"ok": True}