"""Đọc bốn file CSV gốc của RetailRocket."""

from pathlib import Path

import polars as pl


def read_events(raw_folder: Path) -> pl.DataFrame:
    return pl.read_csv(raw_folder / "events.csv").select("timestamp", "visitorid", "event", "itemid")


def read_category_tree(raw_folder: Path) -> pl.DataFrame:
    return pl.read_csv(raw_folder / "category_tree.csv").rename({"categoryid": "category_id", "parentid": "parent_id"})


def read_item_properties(raw_folder: Path) -> pl.DataFrame:
    parts = [
        pl.read_csv(
            raw_folder / f"item_properties_part{part}.csv", schema_overrides={"property": pl.String, "value": pl.String}
        )
        for part in (1, 2)
    ]
    return pl.concat(parts)
