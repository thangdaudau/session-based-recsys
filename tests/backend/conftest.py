"""Bộ bảng tí hon, ghi ra đĩa đúng định dạng của job offline.

Danh mục: 1 Điện tử > 2 Máy tính > 3 Laptop;  1 > 4 Điện thoại;  5 không có tên, là con của 4;  6 Thời trang.
Item 10, 11, 12 hay đi cùng nhau. Item 20 là item lạnh, chỉ có thuộc tính. Item 30 không có thông tin gì.
"""

import json
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from demo_realbased.backend.tables import Tables, load_tables

VERSION = "tiny"
NEIGHBOR_COLUMNS = 3


def write_sessions(path: Path, sessions: dict[int, list[int]]) -> None:
    pl.DataFrame(
        {
            "session_id": list(sessions),
            "items": list(sessions.values()),
            "timestamps": [
                [session_id * 100 + step for step in range(len(items))] for session_id, items in sessions.items()
            ],
            "events": [["view"] * len(items) for items in sessions.values()],
        }
    ).write_parquet(path)


def write_content(folder: Path, neighbors: dict[int, list[tuple[int, float, int]]]) -> None:
    ids = np.full((len(neighbors), NEIGHBOR_COLUMNS), -1, dtype=np.int32)
    similarities = np.zeros(ids.shape, dtype=np.float32)
    shared = np.zeros(ids.shape, dtype=np.uint8)
    for row, entries in enumerate(neighbors.values()):
        for column, (neighbor_id, similarity, shared_count) in enumerate(entries):
            ids[row, column], similarities[row, column], shared[row, column] = neighbor_id, similarity, shared_count
    np.save(folder / "content_items.npy", np.array(list(neighbors), dtype=np.int32))
    np.save(folder / "content_neighbor_item_ids.npy", ids)
    np.save(folder / "content_neighbor_similarities.npy", similarities)
    np.save(folder / "content_neighbor_shared_properties.npy", shared)
    np.save(folder / "content_property_counts.npy", np.full(len(neighbors), 9, dtype=np.uint8))


@pytest.fixture(scope="session")
def data_folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    data = tmp_path_factory.mktemp("data")
    folder = data / "tables" / VERSION
    folder.mkdir(parents=True)
    (data / "tables" / "CURRENT").write_text(VERSION + "\n", encoding="utf-8")
    (folder / "metadata.json").write_text(json.dumps({"demo_now": 1_000}), encoding="utf-8")
    metrics = {"hit_rate": 0.5, "mean_reciprocal_rank": 0.25, "predictions": 4, "sessions": 2}
    (folder / "replay_metrics.json").write_text(json.dumps(metrics), encoding="utf-8")

    pl.DataFrame(
        [
            (10, 3, True, 100.0, 50),
            (11, 3, False, 200.0, 40),
            (12, 4, True, 0.0, 30),
            (13, 5, True, None, 5),
            (14, 6, True, 70.0, 60),
            (20, 3, True, 90.0, 0),
            (30, None, False, None, 0),
        ],
        schema=["item_id", "category_id", "available", "price", "event_count"],
        orient="row",
    ).write_parquet(folder / "items.parquet")
    pl.DataFrame(
        [
            (1, None, "Điện tử"),
            (2, 1, "Máy tính"),
            (3, 2, "Laptop"),
            (4, 1, "Điện thoại"),
            (5, 4, None),
            (6, None, "Thời trang"),
        ],
        schema=["category_id", "parent_id", "name"],
        orient="row",
    ).write_parquet(folder / "categories.parquet")
    write_sessions(folder / "train_sessions.parquet", {1: [10, 11, 12], 2: [10, 11], 3: [10, 12], 4: [14, 14]})
    write_sessions(folder / "test_sessions.parquet", {7: [10, 20, 11], 8: [14, 12], 9: [20, 10]})
    write_content(
        folder,
        {
            10: [(20, 0.9, 7), (13, 0.8, 5), (11, 0.7, 4)],
            20: [(10, 0.9, 7), (11, 0.6, 3), (14, 0.1, 1)],
        },
    )
    return data


@pytest.fixture(scope="session")
def tables(data_folder: Path) -> Tables:
    return load_tables(data_folder / "tables" / VERSION)
