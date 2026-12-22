"""Điểm khởi động của backend: đọc cấu hình từ biến môi trường."""

import os
from pathlib import Path

from demo_realbased.backend.app import create_app

PROJECT_FOLDER = Path(__file__).resolve().parents[3]

app = create_app(
    data_folder=Path(os.environ.get("DEMO_DATA_FOLDER", PROJECT_FOLDER / "data")),
    instance=os.environ.get("DEMO_INSTANCE", "backend-1"),
)
