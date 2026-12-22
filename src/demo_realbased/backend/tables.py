"""Nạp các bảng do job offline dựng vào RAM. Mã item nhỏ và gần liền nhau nên dùng thẳng làm chỉ số mảng."""

import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
from numpy.typing import NDArray

NO_CATEGORY = -1

type Session = tuple[list[int], list[int], list[str], list[float]]
"""(item, thời điểm, loại event, trọng số) theo thứ tự thời gian, đúng định dạng của thư viện wsknn."""


@dataclass(frozen=True)
class ItemTable:
    """Mọi mảng đều đánh chỉ số bằng item_id."""

    exists: NDArray[np.bool_]
    category_ids: NDArray[np.int64]
    available: NDArray[np.bool_]
    prices: NDArray[np.float64]
    event_counts: NDArray[np.int64]
    by_popularity: NDArray[np.int64]
    """item_id sắp theo event_count giảm dần."""


@dataclass(frozen=True)
class CategoryTable:
    parents: dict[int, int | None]
    names: dict[int, str]
    branches: dict[int, NDArray[np.int64]]
    """Danh mục -> chính nó và mọi danh mục con cháu."""


@dataclass(frozen=True)
class ContentTable:
    """Hàng thứ r ứng với item_ids[r]; ô trống trong neighbor_ids là -1."""

    rows: dict[int, int]
    neighbor_ids: NDArray[np.int32]
    similarities: NDArray[np.float32]
    shared_properties: NDArray[np.uint8]
    property_counts: NDArray[np.uint8]


@dataclass(frozen=True)
class Tables:
    demo_now: int
    items: ItemTable
    categories: CategoryTable
    content: ContentTable
    train_sessions: dict[int, Session]
    test_sessions: dict[int, Session]


def current_tables_folder(data_folder: Path) -> Path:
    """File CURRENT chứa tên phiên bản bảng đang phục vụ."""
    tables_folder = data_folder / "tables"
    return tables_folder / (tables_folder / "CURRENT").read_text(encoding="utf-8").strip()


def load_sessions(path: Path) -> dict[int, Session]:
    sessions = pl.read_parquet(path)
    columns = (sessions[name].to_list() for name in ("session_id", "items", "timestamps", "events"))
    return {
        session_id: (items, timestamps, events, [])
        for session_id, items, timestamps, events in zip(*columns, strict=True)
    }


def load_items(path: Path) -> ItemTable:
    items = pl.read_parquet(path)
    item_ids = items["item_id"].to_numpy()
    size = int(item_ids.max()) + 1

    def by_item_id(column: str, empty: float | bool, dtype: type[Any]) -> NDArray[Any]:
        values = np.full(size, empty, dtype=dtype)
        values[item_ids] = items[column].fill_null(empty).to_numpy()
        return values

    exists = np.zeros(size, dtype=np.bool_)
    exists[item_ids] = True
    return ItemTable(
        exists=exists,
        category_ids=by_item_id("category_id", NO_CATEGORY, np.int64),
        available=by_item_id("available", False, np.bool_),
        prices=by_item_id("price", 0.0, np.float64),
        event_counts=by_item_id("event_count", 0, np.int64),
        by_popularity=items.sort("event_count", "item_id", descending=[True, False])["item_id"].to_numpy(),
    )


def load_categories(path: Path) -> CategoryTable:
    categories = pl.read_parquet(path)
    parents: dict[int, int | None] = dict(categories.select("category_id", "parent_id").iter_rows())
    members: defaultdict[int, list[int]] = defaultdict(list)
    for category_id in parents:
        ancestor: int | None = category_id
        while ancestor is not None:
            members[ancestor].append(category_id)
            ancestor = parents.get(ancestor)
    return CategoryTable(
        parents=parents,
        names=dict(categories.drop_nulls("name").select("category_id", "name").iter_rows()),
        branches={category_id: np.array(ids, dtype=np.int64) for category_id, ids in members.items()},
    )


def load_content(folder: Path) -> ContentTable:
    item_ids: list[int] = np.load(folder / "content_items.npy").tolist()
    return ContentTable(
        rows={item_id: row for row, item_id in enumerate(item_ids)},
        neighbor_ids=np.load(folder / "content_neighbor_item_ids.npy"),
        similarities=np.load(folder / "content_neighbor_similarities.npy"),
        shared_properties=np.load(folder / "content_neighbor_shared_properties.npy"),
        property_counts=np.load(folder / "content_property_counts.npy"),
    )


def load_tables(folder: Path) -> Tables:
    metadata: dict[str, int] = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    return Tables(
        demo_now=metadata["demo_now"],
        items=load_items(folder / "items.parquet"),
        categories=load_categories(folder / "categories.parquet"),
        content=load_content(folder),
        train_sessions=load_sessions(folder / "train_sessions.parquet"),
        test_sessions=load_sessions(folder / "test_sessions.parquet"),
    )
