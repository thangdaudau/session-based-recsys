import math

import polars as pl
import pytest

from demo_realbased.offline_job import content_similarity
from demo_realbased.offline_job.content_similarity import build_content_matrices, nearest_items


@pytest.fixture(autouse=True)
def keep_common_features(monkeypatch: pytest.MonkeyPatch) -> None:
    # Với 4 item thì ngưỡng 10% sẽ loại mọi đặc trưng
    monkeypatch.setattr(content_similarity, "MAX_ITEM_SHARE_PER_FEATURE", 0.75)


def test_neighbors_are_ranked_by_tfidf_cosine_and_exclude_the_item_itself() -> None:
    properties = pl.DataFrame(
        [(1, "a", "x y"), (2, "a", "x y"), (3, "a", "x"), (4, "a", "z")]
        + [(item, "constant", "same") for item in (1, 2, 3, 4)]
        + [(1, "available", "1"), (3, "available", "1")],
        schema=["itemid", "property", "value"],
        orient="row",
    )

    matrices = build_content_matrices(properties)
    neighbors = nearest_items(matrices, 0, 4, threads=1)

    # x có ở 3/4 item, y ở 2/4 item; z chỉ ở một item nên bị bỏ
    weight_x, weight_y = math.log(4 / 3) + 1, math.log(4 / 2) + 1
    assert neighbors.item_ids[0, :3].tolist() == [2, 3, -1]
    assert neighbors.similarities[0, 0] == pytest.approx(1)
    assert neighbors.similarities[0, 1] == pytest.approx(weight_x / math.hypot(weight_x, weight_y))
    assert neighbors.item_ids[3, 0] == -1
    # item 1 và 2 trùng trọn giá trị của "a"; "constant" và "available" không được tính
    assert neighbors.shared_properties[0, :2].tolist() == [1, 0]


def test_chunks_give_the_same_result_as_one_pass() -> None:
    rows = [(item, "p", f"t{item % 3} u{item % 2}") for item in range(1, 13)]
    matrices = build_content_matrices(pl.DataFrame(rows, schema=["itemid", "property", "value"], orient="row"))

    whole = nearest_items(matrices, 0, 12, threads=1)
    second_half = nearest_items(matrices, 6, 12, threads=1)

    assert (whole.similarities[6:] == second_half.similarities).all()
    assert [set(row) for row in whole.item_ids[6:].tolist()] == [set(row) for row in second_half.item_ids.tolist()]
