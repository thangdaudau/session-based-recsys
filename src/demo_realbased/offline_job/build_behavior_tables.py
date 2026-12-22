"""Job offline, phần hành vi: phiên, thông tin item, cây danh mục và metadata.

Chạy: python -m demo_realbased.offline_job.build_behavior_tables --raw <thư mục CSV> --out <thư mục bảng>
"""

import argparse
import json
from pathlib import Path

import polars as pl

from demo_realbased.offline_job.raw_data import read_category_tree, read_events, read_item_properties
from demo_realbased.offline_job.sessions import DemoWindow, build_sessions, demo_window, split_sessions

PRICE_PROPERTY = "790"
CATEGORY_NAMES_FILE = Path(__file__).with_name("category_names.csv")


def build_categories(category_tree: pl.DataFrame) -> pl.DataFrame:
    """Cây danh mục kèm tên giả lập; danh mục không có event trước mốc demo thì không có tên."""
    names = pl.read_csv(CATEGORY_NAMES_FILE).select("category_id", "name")
    return category_tree.join(names, on="category_id", how="left").sort("category_id")


def latest_property_values(item_properties: pl.DataFrame, before: int) -> pl.DataFrame:
    """Giá trị gần nhất trước mốc `before` của mỗi cặp (item, thuộc tính)."""
    return (
        item_properties.filter(pl.col("timestamp") < before)
        .sort("timestamp", maintain_order=True)
        .unique(["itemid", "property"], keep="last", maintain_order=True)
    )


def build_items(events: pl.DataFrame, item_properties: pl.DataFrame, window: DemoWindow) -> pl.DataFrame:
    """Mọi item có trong catalog hoặc có event trước khi hết khúc demo.

    event_count đếm event trong [start, test_start), dùng để xếp hàng phổ biến.
    """
    latest = latest_property_values(item_properties, window.test_start)

    def column(property_name: str, value: pl.Expr, name: str) -> pl.DataFrame:
        return latest.filter(pl.col("property") == property_name).select("itemid", value.alias(name))

    event_counts = (
        events.filter(pl.col("timestamp").is_between(window.start, window.test_start, closed="left"))
        .group_by("itemid")
        .agg(pl.len().cast(pl.Int64).alias("event_count"))
    )
    item_ids = pl.concat(
        [item_properties.select("itemid"), events.filter(pl.col("timestamp") < window.end).select("itemid")]
    ).unique()
    price = pl.col("value").str.strip_prefix("n").cast(pl.Float64)
    return (
        item_ids.join(column("categoryid", pl.col("value").cast(pl.Int64), "category_id"), on="itemid", how="left")
        .join(column("available", pl.col("value") == "1", "available"), on="itemid", how="left")
        .join(column(PRICE_PROPERTY, price, "price"), on="itemid", how="left")
        .join(event_counts, on="itemid", how="left")
        .with_columns(pl.col("event_count").fill_null(0), pl.col("available").fill_null(False))
        .rename({"itemid": "item_id"})
        .sort("item_id")
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    out: Path = arguments.out
    out.mkdir(parents=True, exist_ok=True)

    events = read_events(arguments.raw)
    item_properties = read_item_properties(arguments.raw)
    first_event_timestamp = events.select(pl.col("timestamp").min()).item()
    window = demo_window(first_event_timestamp)
    train_sessions, test_sessions = split_sessions(build_sessions(events), window)
    items = build_items(events, item_properties, window)

    train_sessions.write_parquet(out / "train_sessions.parquet")
    test_sessions.write_parquet(out / "test_sessions.parquet")
    items.write_parquet(out / "items.parquet")
    build_categories(read_category_tree(arguments.raw)).write_parquet(out / "categories.parquet")
    metadata = {
        "window_start": window.start,
        "demo_now": window.test_start,
        "window_end": window.end,
        "train_sessions": train_sessions.height,
        "test_sessions": test_sessions.height,
        "items": items.height,
        "last_train_timestamp": train_sessions.select(pl.col("last_timestamp").max()).item(),
    }
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
