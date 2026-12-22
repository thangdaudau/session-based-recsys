"""Kho trạng thái phiên trong RAM của một máy phục vụ; phiên hết hạn sau 30 phút không thao tác."""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from threading import Lock
from typing import Literal

SESSION_TTL_SECONDS = 30 * 60

type EventName = Literal["view", "addtocart", "transaction"]


@dataclass(frozen=True)
class SessionEvent:
    item_id: int
    event: EventName


@dataclass
class _StoredSession:
    last_active: float
    events: list[SessionEvent] = field(default_factory=list[SessionEvent])


class SessionStore:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._sessions: dict[str, _StoredSession] = {}
        self._lock = Lock()

    def add_event(self, session_id: str, event: SessionEvent) -> None:
        with self._lock:
            self._drop_expired()
            # Xoá rồi thêm lại để dict luôn xếp phiên lâu không thao tác nhất lên đầu
            session = self._sessions.pop(session_id, None) or _StoredSession(self._clock())
            session.last_active = self._clock()
            session.events.append(event)
            self._sessions[session_id] = session

    def events(self, session_id: str) -> list[SessionEvent]:
        with self._lock:
            self._drop_expired()
            session = self._sessions.get(session_id)
            return list(session.events) if session else []

    def delete(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    def _drop_expired(self) -> None:
        oldest_allowed = self._clock() - SESSION_TTL_SECONDS
        while self._sessions:
            session_id = next(iter(self._sessions))
            if self._sessions[session_id].last_active >= oldest_allowed:
                return
            del self._sessions[session_id]
