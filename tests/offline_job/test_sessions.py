import polars as pl

from demo_realbased.offline_job.sessions import DAY_MS, SESSION_GAP_MS, build_sessions, demo_window, split_sessions


def make_events(rows: list[tuple[int, int, int]]) -> pl.DataFrame:
    events = pl.DataFrame(rows, schema=["timestamp", "visitorid", "itemid"], orient="row")
    return events.with_columns(pl.lit("view").alias("event"))


def test_session_splits_on_visitor_and_on_gap_longer_than_30_minutes() -> None:
    gap = SESSION_GAP_MS
    events = make_events([(0, 1, 10), (gap, 1, 11), (2 * gap + 1, 1, 12), (2 * gap + 2, 1, 13), (0, 2, 20), (5, 2, 21)])

    sessions = build_sessions(events)

    assert sessions["items"].to_list() == [[10, 11], [12, 13], [20, 21]]


def test_lone_sessions_are_dropped_but_keep_their_id() -> None:
    sessions = build_sessions(make_events([(0, 1, 10), (0, 2, 20), (1, 2, 21)]))

    assert sessions["session_id"].to_list() == [1]


def test_sessions_are_split_by_their_last_event() -> None:
    window = demo_window(first_event_timestamp=3 * 60 * 60 * 1000)
    before_test = window.test_start - 1
    events = make_events(
        [(before_test - 1, 1, 10), (before_test, 1, 11), (before_test, 2, 20), (window.test_start, 2, 21)]
        + [(window.end - 1, 3, 30), (window.end, 3, 31)]
    )

    train, test = split_sessions(build_sessions(events), window)

    assert window.start == 90 * DAY_MS
    assert window.test_start == 128 * DAY_MS
    assert train["items"].to_list() == [[10, 11]]
    assert test["items"].to_list() == [[20, 21]]
