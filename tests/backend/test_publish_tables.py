import shutil
import sys
from pathlib import Path

import pytest

from demo_realbased.backend import publish_tables
from demo_realbased.backend.replay import Replay
from demo_realbased.backend.session_model import SessionModel
from demo_realbased.backend.tables import Tables


@pytest.fixture
def data_with_new_version(data_folder: Path, tmp_path: Path) -> Path:
    """Phiên bản "tiny" đang phục vụ, phiên bản "new" chờ được đưa vào."""
    data = tmp_path / "data"
    shutil.copytree(data_folder, data)
    shutil.copytree(data / "tables" / "tiny", data / "tables" / "new")
    (data / "tables" / "new" / publish_tables.METRICS_FILE).unlink()
    return data


def publish_new_version(data: Path, monkeypatch: pytest.MonkeyPatch) -> int:
    monkeypatch.setattr(sys, "argv", ["publish_tables", str(data), "new"])
    return publish_tables.main()


def served_version(data: Path) -> str:
    return (data / "tables" / "CURRENT").read_text(encoding="utf-8").strip()


def test_tables_that_miss_the_notebook_result_are_not_served(
    data_with_new_version: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert publish_new_version(data_with_new_version, monkeypatch) == 1

    assert served_version(data_with_new_version) == "tiny"
    assert not (data_with_new_version / "tables" / "new" / publish_tables.METRICS_FILE).exists()


@pytest.fixture
def matching_notebook(tables: Tables, monkeypatch: pytest.MonkeyPatch) -> None:
    """Coi kết quả trên bộ bảng tí hon là kết quả của notebook."""
    replay = Replay(SessionModel(tables.train_sessions), tables.train_sessions, tables.test_sessions)
    monkeypatch.setattr(publish_tables, "NOTEBOOK_METRICS", replay.evaluate(replay.session_ids))


@pytest.mark.usefixtures("matching_notebook")
def test_tables_that_match_are_served(data_with_new_version: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert publish_new_version(data_with_new_version, monkeypatch) == 0

    assert served_version(data_with_new_version) == "new"


@pytest.mark.usefixtures("matching_notebook")
def test_incomplete_tables_are_not_served(data_with_new_version: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (data_with_new_version / "tables" / "new" / "content_neighbor_item_ids.npy").unlink()

    with pytest.raises(FileNotFoundError, match="content_neighbor_item_ids"):
        publish_new_version(data_with_new_version, monkeypatch)

    assert served_version(data_with_new_version) == "tiny"
