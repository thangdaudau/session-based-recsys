"""Chấm lại mô hình trên tập test rồi mới cho một phiên bản bảng vào phục vụ.

Chạy: python -m demo_realbased.backend.publish_tables <thư mục dữ liệu> <tên phiên bản>
"""

import argparse
import dataclasses
import json
import sys
from pathlib import Path

from demo_realbased.backend.replay import Replay, ReplayMetrics
from demo_realbased.backend.session_model import SessionModel
from demo_realbased.backend.tables import load_sessions

METRICS_FILE = "replay_metrics.json"

# Kết quả của WSKNN ở khúc 2 trong recsys_results/2026-12-21_01-28
NOTEBOOK_METRICS = ReplayMetrics(
    hit_rate=0.5575084631008802, mean_reciprocal_rank=0.3509781356466396, predictions=36925, sessions=15003
)
TOLERANCE = 0.0005


def matches_notebook(metrics: ReplayMetrics) -> bool:
    return (
        abs(metrics.hit_rate - NOTEBOOK_METRICS.hit_rate) <= TOLERANCE
        and abs(metrics.mean_reciprocal_rank - NOTEBOOK_METRICS.mean_reciprocal_rank) <= TOLERANCE
        and metrics.predictions == NOTEBOOK_METRICS.predictions
        and metrics.sessions == NOTEBOOK_METRICS.sessions
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_folder", type=Path)
    parser.add_argument("version")
    arguments = parser.parse_args()
    tables_folder: Path = arguments.data_folder / "tables"
    version: str = arguments.version

    train_sessions = load_sessions(tables_folder / version / "train_sessions.parquet")
    test_sessions = load_sessions(tables_folder / version / "test_sessions.parquet")
    replay = Replay(SessionModel(train_sessions), train_sessions, test_sessions)
    metrics = replay.evaluate(replay.session_ids)
    print(f"Backend:  {metrics}\nNotebook: {NOTEBOOK_METRICS}")
    if not matches_notebook(metrics):
        print("Lệch so với notebook, giữ nguyên phiên bản đang phục vụ.", file=sys.stderr)
        return 1

    (tables_folder / version / METRICS_FILE).write_text(json.dumps(dataclasses.asdict(metrics)), encoding="utf-8")
    unfinished = tables_folder / "CURRENT.partial"
    unfinished.write_text(version, encoding="utf-8")
    unfinished.replace(tables_folder / "CURRENT")
    print(f"Đang phục vụ phiên bản {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
