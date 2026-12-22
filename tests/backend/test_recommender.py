import pytest

from demo_realbased.backend.content_model import ContentCandidate
from demo_realbased.backend.recommender import Candidate, Filters, PopularCandidate, Recommender
from demo_realbased.backend.session_model import SessionCandidate, SessionModel
from demo_realbased.backend.tables import Tables

NO_FILTER = Filters()


@pytest.fixture(scope="module")
def recommender(tables: Tables) -> Recommender:
    return Recommender(tables, SessionModel(tables.train_sessions))


def ids(candidates: list[Candidate]) -> list[int]:
    return [candidate.item_id for candidate in candidates]


def test_session_items_come_first_and_content_only_fills_the_gap(recommender: Recommender) -> None:
    candidates = recommender.recommend_next([10], NO_FILTER, count=20)

    # Ba phiên hàng xóm chứa 10, hai phiên chứa 11, hai phiên chứa 12; 20 và 13 chỉ có từ content-based
    assert set(ids(candidates[:3])) == {10, 11, 12}
    assert all(isinstance(candidate, SessionCandidate) for candidate in candidates[:3])
    assert ids(candidates[3:]) == [20, 13]
    assert all(isinstance(candidate, ContentCandidate) for candidate in candidates[3:])


def test_content_is_not_used_when_the_session_model_has_enough(recommender: Recommender) -> None:
    candidates = recommender.recommend_next([10], NO_FILTER, count=2)

    assert len(candidates) == 2
    assert all(isinstance(candidate, SessionCandidate) for candidate in candidates)


def test_explanation_counts_neighbor_sessions_that_contain_the_item(recommender: Recommender) -> None:
    candidates = recommender.recommend_next([10], NO_FILTER, count=3)

    counts = {
        c.item_id: (c.sessions_with_item, c.neighbor_sessions) for c in candidates if isinstance(c, SessionCandidate)
    }
    assert counts == {10: (3, 3), 11: (2, 3), 12: (2, 3)}


def test_cold_item_gets_content_recommendations(recommender: Recommender) -> None:
    candidates = recommender.recommend_next([20], NO_FILTER, count=20)

    assert ids(candidates) == [10, 11, 14]
    assert all(isinstance(candidate, ContentCandidate) for candidate in candidates)


def test_content_score_weights_recent_items_more(recommender: Recommender) -> None:
    # 11 giống 10 (0.7) và 20 (0.6): 0.5 * 0.7 + 1.0 * 0.6; 10 chỉ giống 20: 1.0 * 0.9
    content = [c for c in recommender.recommend_next([10, 20], NO_FILTER, 20) if isinstance(c, ContentCandidate)]

    assert ids(list(content)) == [20, 13, 14]
    assert content[0].score == pytest.approx(0.5 * 0.9)
    assert content[0].similar_to == 10


def test_filters_apply_to_both_models(recommender: Recommender) -> None:
    filters = Filters(category_id=3, in_stock_only=True, excluded_items={10})

    # 11 hết hàng, 12 và 13 khác danh mục, 10 bị loại
    assert ids(recommender.recommend_next([10], filters, count=20)) == [20]


def test_category_filter_includes_descendants_and_fills_with_popular_items(recommender: Recommender) -> None:
    candidates = recommender.recommend_next([14], Filters(category_id=4), count=20)

    assert candidates == [PopularCandidate(12), PopularCandidate(13)]


def test_empty_session_gets_popular_items(recommender: Recommender) -> None:
    assert ids(recommender.recommend_next([], Filters(excluded_items={14}), count=3)) == [10, 11, 12]


def test_items_nobody_viewed_are_not_popular(recommender: Recommender) -> None:
    # Danh mục 3 còn có item 20, chưa có event nào
    assert recommender.popular_items(Filters(category_id=3), count=5) == [PopularCandidate(10), PopularCandidate(11)]


def test_item_without_any_data_gives_nothing(recommender: Recommender) -> None:
    assert recommender.recommend_next([30], NO_FILTER, count=20) == []


def test_similar_items_are_filtered(recommender: Recommender) -> None:
    assert [c.item_id for c in recommender.similar_items(20, Filters(in_stock_only=True), count=5)] == [10, 14]
