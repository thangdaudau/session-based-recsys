from demo_realbased.backend.session_store import SESSION_TTL_SECONDS, SessionEvent, SessionStore


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_session_expires_after_30_minutes_without_activity() -> None:
    clock = FakeClock()
    store = SessionStore(clock)
    first, second = SessionEvent(1, "view"), SessionEvent(2, "addtocart")

    store.add_event("a", first)
    clock.now = SESSION_TTL_SECONDS
    store.add_event("a", second)
    assert store.events("a") == [first, second]

    clock.now += SESSION_TTL_SECONDS
    assert store.events("a") == [first, second]
    clock.now += 1
    assert store.events("a") == []


def test_active_sessions_do_not_keep_older_ones_alive() -> None:
    clock = FakeClock()
    store = SessionStore(clock)
    store.add_event("old", SessionEvent(1, "view"))
    clock.now = 100
    store.add_event("active", SessionEvent(2, "view"))
    clock.now = SESSION_TTL_SECONDS + 1

    assert store.events("active") != []
    assert store.events("old") == []


def test_deleted_session_is_gone() -> None:
    store = SessionStore()
    store.add_event("a", SessionEvent(1, "view"))
    store.delete("a")

    assert store.events("a") == []
