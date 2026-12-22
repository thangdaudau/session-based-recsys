import csv
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from demo_realbased.backend.app import create_app


@pytest.fixture
def client(data_folder: Path) -> Iterator[TestClient]:
    with TestClient(create_app(data_folder, instance="test")) as test_client:
        yield test_client


def recommended_ids(client: TestClient, query: str = "") -> list[int]:
    return [entry["item"]["item_id"] for entry in client.get(f"/api/session/recommendations{query}").json()]


def test_health_names_the_instance(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.json() == {"status": "ok", "instance": "test", "demo_now": 1000}
    assert response.headers["X-Served-By"] == "test"


def test_category_tree_counts_whole_branches(client: TestClient) -> None:
    nodes = {node["name"]: node for node in client.get("/api/categories").json()}

    assert list(nodes) == ["Điện tử", "Máy tính", "Laptop", "Thời trang", "Điện thoại"]
    assert nodes["Điện tử"]["item_count"] == 5
    assert nodes["Điện tử"]["in_stock_count"] == 4
    assert nodes["Điện thoại"] == {
        "category_id": 4,
        "parent_id": 1,
        "name": "Điện thoại",
        "item_count": 2,
        "in_stock_count": 2,
        "event_count": 35,
    }


def test_items_are_filtered_and_paged(client: TestClient) -> None:
    page = client.get("/api/items?category_id=1&in_stock_only=true&offset=1&count=2").json()

    assert [item["item_id"] for item in page["items"]] == [12, 13]
    assert page["total"] == 4


def test_item_names_and_missing_values(client: TestClient) -> None:
    laptop = client.get("/api/items/10").json()
    in_unnamed_category = client.get("/api/items/13").json()
    unknown = client.get("/api/items/30").json()

    assert laptop["name"] == "Laptop #10"
    assert laptop["category_path"] == ["Điện tử", "Máy tính", "Laptop"]
    assert (in_unnamed_category["name"], in_unnamed_category["category_id"]) == ("Điện thoại #13", 4)
    assert (unknown["name"], unknown["category_id"], unknown["price"]) == ("Sản phẩm chưa phân loại #30", None, None)
    assert client.get("/api/items/12").json()["price"] is None


@pytest.mark.parametrize(
    "path", ["/api/items/999", "/api/items/15", "/api/items/-1", "/api/items?category_id=99", "/api/replay/1"]
)
def test_unknown_ids_return_404(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 404


def test_recommendations_follow_the_session(client: TestClient) -> None:
    assert recommended_ids(client, "?count=2") == [14, 10]

    client.post("/api/session")
    client.post("/api/session/events", json={"item_id": 10, "event": "view"})
    client.post("/api/session/events", json={"item_id": 20, "event": "addtocart"})

    events = client.get("/api/session/events").json()
    assert [(event["item"]["item_id"], event["event"]) for event in events] == [(10, "view"), (20, "addtocart")]
    recommendations = client.get("/api/session/recommendations?current_item=20").json()
    assert 20 not in [entry["item"]["item_id"] for entry in recommendations]
    assert {entry["item"]["item_id"]: entry["already_seen"] for entry in recommendations}[10] is True
    assert recommendations[0]["source"] == "session"
    assert recommendations[-1]["source"] == "content"


def test_without_consent_nothing_is_stored(client: TestClient, data_folder: Path) -> None:
    log_path = data_folder / "event_log" / "test.csv"
    log_before = log_path.read_text(encoding="utf-8")

    response = client.post("/api/session/events", json={"item_id": 10, "event": "view"})

    assert response.status_code == 409
    assert client.get("/api/session/events").json() == []
    assert log_path.read_text(encoding="utf-8") == log_before


def test_withdrawing_consent_deletes_the_session(client: TestClient) -> None:
    client.post("/api/session")
    client.post("/api/session/events", json={"item_id": 10, "event": "view"})
    cookie = client.cookies["session_id"]
    client.delete("/api/session")

    assert "session_id" not in client.cookies
    client.cookies["session_id"] = cookie
    assert client.get("/api/session/events").json() == []


def test_event_log_has_the_same_columns_as_the_raw_dataset(client: TestClient, data_folder: Path) -> None:
    client.post("/api/session")
    client.post("/api/session/events", json={"item_id": 12, "event": "transaction"})

    with (data_folder / "event_log" / "test.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert list(rows[-1]) == ["timestamp", "visitorid", "event", "itemid", "transactionid"]
    assert rows[-1]["visitorid"] == client.cookies["session_id"]
    assert (rows[-1]["event"], rows[-1]["itemid"]) == ("transaction", "12")


def test_explanations(client: TestClient) -> None:
    client.post("/api/session")
    client.post("/api/session/events", json={"item_id": 10, "event": "view"})
    explanations = {
        entry["item"]["item_id"]: entry["explanation"] for entry in client.get("/api/session/recommendations").json()
    }

    assert explanations[11] == "2/3 phiên tương tự có sản phẩm này"
    assert explanations[20] == "Cùng danh mục, trùng 7/9 thuộc tính với Laptop #10"
    assert explanations[13] == "Trùng 5/9 thuộc tính với Laptop #10"


def test_replay_reports_the_rank_of_the_next_item(client: TestClient) -> None:
    overview = client.get("/api/replay").json()
    # Phiên 9 chỉ còn một event sau khi bỏ item 20 chưa từng xuất hiện lúc huấn luyện
    assert sorted(session["session_id"] for session in overview["sessions"]) == [7, 8]
    assert (overview["hit_rate"], overview["prediction_count"]) == (0.5, 4)

    session = client.get("/api/replay/7").json()
    assert [item["item_id"] for item in session["items"]] == [10, 11]
    assert session["dropped_events"] == 1
    step = session["steps"][0]
    assert step["recommendations"][step["rank"] - 1]["item"]["item_id"] == step["next_item"]["item_id"] == 11

    assert client.get("/api/replay/8").json()["steps"][0]["rank"] is None
