"""/history — alerts + interaction events for the current user."""
from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.security import get_current_user_id
from app.db.mongo import alerts_col, events_col
from app.services.emergency import resolve_alert

router = APIRouter(prefix="/history", tags=["history"])


@router.get("/alerts")
async def list_alerts(
    user_id: str = Depends(get_current_user_id),
    limit: int = Query(50, ge=1, le=200),
):
    cur = alerts_col().find({"user_id": user_id}).sort("created_at", -1).limit(limit)
    out = [a async for a in cur]
    for a in out:
        a.pop("_id", None)
    return out


@router.post("/alerts/{alert_id}/cancel")
async def cancel_alert(alert_id: str, user_id: str = Depends(get_current_user_id)):
    ok = await resolve_alert(alert_id, user_id, status="cancelled")
    if not ok:
        raise HTTPException(status_code=404, detail="Alert not found or not active")
    return {"alert_id": alert_id, "status": "cancelled"}


@router.post("/alerts/{alert_id}/resolve")
async def mark_resolved(alert_id: str, user_id: str = Depends(get_current_user_id)):
    ok = await resolve_alert(alert_id, user_id, status="resolved")
    if not ok:
        raise HTTPException(status_code=404, detail="Alert not found or not active")
    return {"alert_id": alert_id, "status": "resolved"}


@router.get("/events")
async def list_events(
    session_id: str | None = None,
    user_id: str = Depends(get_current_user_id),
    limit: int = Query(100, ge=1, le=500),
):
    q: dict = {"user_id": user_id}
    if session_id:
        q["session_id"] = session_id
    cur = events_col().find(q).sort("timestamp", -1).limit(limit)
    out = [e async for e in cur]
    for e in out:
        e.pop("_id", None)
    return out