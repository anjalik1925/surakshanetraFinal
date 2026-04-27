"""Pluggable notifier — swap for Twilio, FCM, etc. in production."""
from __future__ import annotations

import json
from datetime import datetime

import httpx

from app.core.config import get_settings

_settings = get_settings()


async def notify_contacts(contacts: list[dict], payload: dict) -> list[str]:
    """Fan out an SOS notification. Returns the list of notified contact ids."""
    notified: list[str] = []
    if not contacts:
        return notified

    if _settings.NOTIFIER == "webhook" and _settings.NOTIFIER_WEBHOOK_URL:
        async with httpx.AsyncClient(timeout=5) as client:
            for c in contacts:
                try:
                    await client.post(
                        _settings.NOTIFIER_WEBHOOK_URL,
                        json={"contact": c, "payload": payload, "sent_at": datetime.utcnow().isoformat()},
                    )
                    notified.append(c["contact_id"])
                except Exception as exc:  # pragma: no cover
                    print(f"[notifier] webhook failed for {c.get('phone')}: {exc}")
        return notified

    # mock — just log
    for c in contacts:
        print(f"[notifier:mock] → {c.get('name')} ({c.get('phone')}) :: "
              f"{json.dumps(payload)[:140]}")
        notified.append(c["contact_id"])
    return notified