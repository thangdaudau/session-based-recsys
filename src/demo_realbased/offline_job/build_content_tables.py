"""Job offline, phần nội dung: 100 item giống nhất về thuộc tính của mỗi item trong catalog.

Kết quả lưu theo từng khối; chạy lại với cùng --out thì bỏ qua các khối đã có.
Chạy: python -m demo_realbased.offline_job.build_content_tables --raw <thư mục CSV> --out <thư mục bảng>
"""

import argparse
import os
import time
from pathlib import Path

import numpy as np
import polars as pl

from demo_realbased.offline_job.build_behavior_tables import latest_property_values
from demo_realbased.offline_job.content_similarity import ContentMatrices, build_content_matrices, nearest_items
from demo_realbased.offline_job.raw_data import read_events, read_item_properties
from demo_realbased.offline_job.sessions import build_sessions, demo_window, split_sessions

CHUNK_ROWS = 10_000
ARRAY_NAMES = ("item_ids", "similarities", "shared_properties")


def write_chunks(matrices: ContentMatrices, chunk_folder: Path, chunk_limit: int | None) -> list[Path]:
    """Tính và lưu từng khối; trả về đường dẫn mọi khối theo thứ tự hàng."""
    chunk_folder.mkdir(parents=True, exist_ok=True)
    threads = os.cpu_count() or 1
    first_rows = list(range(0, len(matrices.item_ids), CHUNK_ROWS))[:chunk_limit]
    paths: list[Path] = []
    for first_row in first_rows:
        path = chunk_folder / f"{first_row:07d}.npz"
        paths.append(path)
        if path.exists():
            print(f"khối {first_row}: đã có, bỏ qua", flush=True)
            continue
        started = time.monotonic()
        neighbors = nearest_items(matrices, first_row, min(first_row + CHUNK_ROWS, len(matrices.item_ids)), threads)
        unfinished = path.with_suffix(".partial")
        with unfinished.open("wb") as file:
            np.savez(file, **{name: getattr(neighbors, name) for name in ARRAY_NAMES})
        unfinished.rename(path)
        print(f"khối {first_row}: {time.monotonic() - started:.1f} giây", flush=True)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--chunks", type=Path, help="thư mục chứa các khối, mặc định là <out>/chunks")
    parser.add_argument("--chunk-limit", type=int, help="chỉ tính vài khối đầu để đo thời gian, không ghép bảng")
    parser.add_argument("--train-items-only", action="store_true", help="chỉ dùng item có trong phiên huấn luyện")
    arguments = parser.parse_args()
    out: Path = arguments.out
    out.mkdir(parents=True, exist_ok=True)

    events = read_events(arguments.raw)
    window = demo_window(events.select(pl.col("timestamp").min()).item())
    item_properties = read_item_properties(arguments.raw)
    if arguments.train_items_only:
        train_sessions, _ = split_sessions(build_sessions(events), window)
        train_items = train_sessions.select(pl.col("items").explode().unique().alias("itemid"))
        item_properties = item_properties.join(train_items, on="itemid", how="semi")

    started = time.monotonic()
    matrices = build_content_matrices(latest_property_values(item_properties, window.test_start))
    print(f"ma trận TF-IDF {matrices.tfidf.shape}: {time.monotonic() - started:.1f} giây", flush=True)

    paths = write_chunks(matrices, arguments.chunks or out / "chunks", arguments.chunk_limit)
    if arguments.chunk_limit is not None:
        return
    np.save(out / "content_items.npy", matrices.item_ids.astype(np.int32))
    np.save(out / "content_property_counts.npy", np.diff(matrices.property_values.indptr).astype(np.uint8))
    for name in ARRAY_NAMES:
        np.save(out / f"content_neighbor_{name}.npy", np.concatenate([np.load(path)[name] for path in paths]))


if __name__ == "__main__":
    main()
