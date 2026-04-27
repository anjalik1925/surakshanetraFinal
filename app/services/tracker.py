"""Per-session, per-person sliding window of skeleton frames."""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Deque

from app.core.config import get_settings

_settings = get_settings()


class SessionTracker:
    """Holds a bounded deque of the last N frames per (session, person)."""

    def __init__(self, window_size: int | None = None) -> None:
        self.window_size = window_size or _settings.WINDOW_SIZE
        self._data: dict[str, dict[str, Deque[list[list[float]]]]] = defaultdict(dict)
        self._sustained: dict[str, int] = defaultdict(int)

    def push(self, session_id: str, person_id: str, keypoints: list[list[float]]) -> Deque[list[list[float]]]:
        persons = self._data[session_id]
        if person_id not in persons:
            persons[person_id] = deque(maxlen=self.window_size)
        persons[person_id].append(keypoints)
        return persons[person_id]

    def active_persons(self, session_id: str) -> list[str]:
        return list(self._data.get(session_id, {}).keys())

    def sustained_count(self, session_id: str) -> int:
        return self._sustained[session_id]

    def bump_sustained(self, session_id: str, risky: bool) -> int:
        if risky:
            self._sustained[session_id] += 1
        else:
            self._sustained[session_id] = 0
        return self._sustained[session_id]

    def drop(self, session_id: str) -> None:
        self._data.pop(session_id, None)
        self._sustained.pop(session_id, None)


tracker = SessionTracker()