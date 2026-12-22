"""Log mọi sự kiện, chỉ ghi thêm, cùng cột với events.csv của RetailRocket để job offline đọc được."""

import csv
import time
from pathlib import Path
from threading import Lock

from demo_realbased.backend.session_store import SessionEvent

COLUMNS = ("timestamp", "visitorid", "event", "itemid", "transactionid")


class EventLog:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = Lock()
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            self._append(COLUMNS)

    def write(self, session_id: str, event: SessionEvent) -> None:
        self._append((int(time.time() * 1000), session_id, event.event, event.item_id, ""))

    def _append(self, row: tuple[object, ...]) -> None:
        with self._lock, self._path.open("a", newline="", encoding="utf-8") as file:
            csv.writer(file, lineterminator="\n").writerow(row)
