"""Emergency SOS logic: persists Alert + notifies contacts."""
from __future__ import annotations

from app.db.mongo import alerts_col, contacts_col
from app.models.schemas import AlertDoc
from app.services.notifier import notify_contacts


async def trigger_sos(
    *,
    user_id: str,
    session_id: str,
    event_id: str,
    location: dict | None,
    summary: dict,
) -> AlertDoc:
    """Create an active Alert and fan out notifications to user's contacts."""
    contacts = [c async for c in contacts_col().find({"user_id": user_id})]
    # strip mongo _id
    for c in contacts:
        c.pop("_id", None)

    notified = await notify_contacts(
        contacts,
        {"type": "sos", "session_id": session_id, "summary": summary, "location": location},
    )

    alert = AlertDoc(
        user_id=user_id,
        session_id=session_id,
        event_id=event_id,
        location=location,
        notified_contacts=notified,
    )
    await alerts_col().insert_one(alert.model_dump())
    return alert


async def resolve_alert(alert_id: str, user_id: str, status: str = "resolved") -> bool:
    from datetime import datetime
    res = await alerts_col().update_one(
        {"alert_id": alert_id, "user_id": user_id, "status": "active"},
        {"$set": {"status": status, "resolved_at": datetime.utcnow()}},
    )
    return res.modified_count == 1