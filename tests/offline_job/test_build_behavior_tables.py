import polars as pl

from demo_realbased.offline_job.build_behavior_tables import build_items
from demo_realbased.offline_job.sessions import DemoWindow

WINDOW = DemoWindow(start=100, test_start=200, end=300)


def test_items_only_use_properties_and_counts_before_demo_now() -> None:
    events = pl.DataFrame(
        {"timestamp": [50, 150, 160, 200, 250], "visitorid": [1] * 5, "event": ["view"] * 5, "itemid": [1, 1, 1, 1, 9]}
    )
    properties = pl.DataFrame(
        [(10, 1, "categoryid", "7"), (199, 1, "categoryid", "8"), (200, 1, "categoryid", "9")]
        + [(10, 1, "available", "1"), (10, 1, "790", "n12.500"), (250, 2, "available", "1")],
        schema=["timestamp", "itemid", "property", "value"],
        orient="row",
    )

    items = build_items(events, properties, WINDOW)

    assert items.rows(named=True) == [
        {"item_id": 1, "category_id": 8, "available": True, "price": 12.5, "event_count": 2},
        {"item_id": 2, "category_id": None, "available": False, "price": None, "event_count": 0},
        {"item_id": 9, "category_id": None, "available": False, "price": None, "event_count": 0},
    ]
