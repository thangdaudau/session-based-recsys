"""Cắt phiên và chia khúc thời gian, cùng quy ước với notebook đánh giá."""

from dataclasses import dataclass

import polars as pl

SESSION_GAP_MS = 30 * 60 * 1000
DAY_MS = 24 * 60 * 60 * 1000
WINDOW_DAYS = 45
TEST_DAYS = 7
DEMO_WINDOW_INDEX = 2


@dataclass(frozen=True)
class DemoWindow:
    """Khúc thời gian của demo: học trong [start, test_start), phát lại các phiên trong [test_start, end)."""

    start: int
    test_start: int
    end: int


def demo_window(first_event_timestamp: int) -> DemoWindow:
    first_midnight = first_event_timestamp - first_event_timestamp % DAY_MS
    start = first_midnight + DEMO_WINDOW_INDEX * WINDOW_DAYS * DAY_MS
    end = start + WINDOW_DAYS * DAY_MS
    return DemoWindow(start=start, test_start=end - TEST_DAYS * DAY_MS, end=end)


def build_sessions(events: pl.DataFrame) -> pl.DataFrame:
    """Mỗi dòng là một phiên có từ 2 event: session_id, items, timestamps, events, last_timestamp.

    Phiên mới bắt đầu khi đổi khách hoặc khi hai event liền kề cách nhau quá 30 phút.
    """
    starts_new_session = (pl.col("visitorid") != pl.col("visitorid").shift()) | (
        pl.col("timestamp").diff() > SESSION_GAP_MS
    )
    return (
        events.sort("visitorid", "timestamp", maintain_order=True)
        .with_columns(starts_new_session.fill_null(True).cum_sum().cast(pl.Int64).sub(1).alias("session_id"))
        .group_by("session_id", maintain_order=True)
        .agg(
            pl.col("itemid").alias("items"),
            pl.col("timestamp").alias("timestamps"),
            pl.col("event").alias("events"),
            pl.col("timestamp").last().alias("last_timestamp"),
        )
        .filter(pl.col("items").list.len() >= 2)
    )


def split_sessions(sessions: pl.DataFrame, window: DemoWindow) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Trả về (phiên huấn luyện, phiên test). Phiên thuộc phần nào là theo thời điểm event cuối."""
    ends_in_train = pl.col("last_timestamp").is_between(window.start, window.test_start, closed="left")
    ends_in_test = pl.col("last_timestamp").is_between(window.test_start, window.end, closed="left")
    return sessions.filter(ends_in_train), sessions.filter(ends_in_test)
