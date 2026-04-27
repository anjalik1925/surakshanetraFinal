"""WebSocket endpoint: /ws/stream?token=<JWT>."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.core.config import get_settings
from app.core.security import decode_token
from app.db.mongo import events_col, sessions_col

# ✅ FIX: use ML service (NOT infer)
from app.services.ml_service import ml_service

from app.models.schemas import (
    AnalysisResponse,
    FramePacket,
    InteractionEventDoc,
    PersonRole,
)

from app.services.emergency import trigger_sos
from app.services.features import (
    classify_interaction,
    distance_meters,
    flatten_window,
    motion_intensity,
)
from app.services.tracker import tracker

log = logging.getLogger("ws.stream")
router = APIRouter()
settings = get_settings()


# --------------------------
# Helper functions
# --------------------------

def _status_from_score(score: float) -> str:
    if score >= settings.RISK_THRESHOLD * 100:
        return "Risk"
    if score >= 45:
        return "Suspicious"
    return "Normal"


def _roles(persons: list[str], score: float) -> list[PersonRole]:
    out: list[PersonRole] = []
    for i, pid in enumerate(persons):
        if score >= settings.RISK_THRESHOLD * 100:
            out.append(PersonRole(id=pid, role="safe" if i == 0 else "threat"))
        elif score >= 45:
            out.append(PersonRole(id=pid, role="safe" if i == 0 else "monitor"))
        else:
            out.append(PersonRole(id=pid, role="safe"))
    return out


# --------------------------
# WebSocket endpoint
# --------------------------

@router.websocket("/ws/stream")
async def ws_stream(ws: WebSocket) -> None:
    token = ws.query_params.get("token")

    if not token:
        await ws.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        claims = decode_token(token)
        user_id = claims["sub"]
    except Exception:
        await ws.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await ws.accept()
    log.info("ws stream opened user=%s", user_id)

    try:
        while True:
            raw: dict[str, Any] = await ws.receive_json()

            try:
                packet = FramePacket(**raw)
            except Exception as exc:
                await ws.send_json({"error": f"bad frame: {exc}"})
                continue

            # --------------------------
            # 1. Update tracker windows
            # --------------------------
            windows = {}
            for p in packet.persons:
                windows[p.id] = tracker.push(packet.session_id, p.id, p.keypoints)

            person_ids = list(windows.keys())

            # --------------------------
            # 2. Feature computation
            # --------------------------
            if len(person_ids) >= 2:
                a, b = person_ids[0], person_ids[1]
                dist = distance_meters(windows[a][-1], windows[b][-1])
            else:
                dist = 999.0

            motion = max((motion_intensity(w) for w in windows.values()), default=0.0)

            sequences = [flatten_window(w) for w in windows.values() if len(w) >= 2]

            # --------------------------
            # 3. ML Inference (FIXED)
            # --------------------------
            if sequences:
                skeleton = sequences[0]  # MVP: first person
            else:
                skeleton = [[0.0] * 75]

            ml_out = ml_service.predict(skeleton)

            # convert to existing pipeline format
            result = {
                "risk_score": ml_out["risk_score"] * 100,
                "confidence": ml_out["risk_score"],
                "label": ml_out["label"].lower(),
            }

            interaction = classify_interaction(dist, motion)
            status_str = _status_from_score(result["risk_score"])

            # --------------------------
            # 4. Save event
            # --------------------------
            event = InteractionEventDoc(
                session_id=packet.session_id,
                user_id=user_id,
                timestamp=packet.timestamp,
                persons=person_ids,
                distance=dist,
                motion=motion,
                risk_score=result["risk_score"],
                confidence=result["confidence"],
                label=result["label"],
                interaction=interaction,
            )

            asyncio.create_task(events_col().insert_one(event.model_dump()))

            asyncio.create_task(
                sessions_col().update_one(
                    {"session_id": packet.session_id, "user_id": user_id},
                    {"$set": {"active_persons": person_ids}},
                    upsert=False,
                )
            )

            # --------------------------
            # 5. Alert logic
            # --------------------------
            is_risky = result["risk_score"] >= settings.RISK_THRESHOLD * 100
            sustained = tracker.bump_sustained(packet.session_id, is_risky)

            alert_id: str | None = None

            if is_risky and sustained >= settings.RISK_SUSTAIN_FRAMES:
                alert = await trigger_sos(
                    user_id=user_id,
                    session_id=packet.session_id,
                    event_id=event.event_id,
                    location=packet.location,
                    summary={
                        "risk_score": result["risk_score"],
                        "distance": dist,
                        "motion": motion,
                        "interaction": interaction,
                        "persons": person_ids,
                    },
                )
                alert_id = alert.alert_id
                tracker.bump_sustained(packet.session_id, False)

            # --------------------------
            # 6. Send response
            # --------------------------
            resp = AnalysisResponse(
                status=status_str,
                distance=dist,
                motion=motion,
                risk_score=result["risk_score"],
                confidence=result["confidence"],
                interaction=interaction,
                persons=_roles(person_ids, result["risk_score"]),
                alert_id=alert_id,
            )

            await ws.send_json(resp.model_dump())

    except WebSocketDisconnect:
        log.info("ws stream closed user=%s", user_id)

    except Exception as exc:
        log.exception("ws stream error: %s", exc)
        try:
            await ws.close(code=status.WS_1011_INTERNAL_ERROR)
        except Exception:
            pass