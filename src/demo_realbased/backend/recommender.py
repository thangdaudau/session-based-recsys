"""Luồng gợi ý: retrieval và scoring -> filtering -> ordering -> bọc lót item lạnh -> nguồn để giải thích."""

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

from demo_realbased.backend.content_model import ContentCandidate, ContentModel
from demo_realbased.backend.session_model import SessionCandidate, SessionModel
from demo_realbased.backend.tables import Tables


@dataclass(frozen=True)
class PopularCandidate:
    item_id: int


type Candidate = SessionCandidate | ContentCandidate | PopularCandidate


@dataclass(frozen=True)
class Filters:
    category_id: int | None = None
    in_stock_only: bool = False
    excluded_items: Collection[int] = field(default_factory=frozenset[int])


class Recommender:
    def __init__(self, tables: Tables, session_model: SessionModel) -> None:
        self._items = tables.items
        self._branches = tables.categories.branches
        self._session_model = session_model
        self._content_model = ContentModel(tables.content)

    def recommend_next(self, session_items: Sequence[int], filters: Filters, count: int) -> list[Candidate]:
        """Gợi ý tiếp theo trong phiên. WSKNN luôn đứng trước, content-based chỉ điền chỗ còn thiếu."""
        if not session_items:
            return list(self.popular_items(filters, count))
        chosen: list[Candidate] = []
        self._fill(chosen, self._session_model.retrieve_and_score(session_items), filters, count)
        if len(chosen) < count:
            self._fill(chosen, self._content_model.retrieve_and_score(session_items), filters, count)
        if len(chosen) < count and filters.category_id is not None:
            self._fill(chosen, self.popular_items(filters, count * 2), filters, count)
        return chosen

    def similar_items(self, item_id: int, filters: Filters, count: int) -> list[ContentCandidate]:
        candidates = self._content_model.similar_items(item_id)
        return [candidate for candidate in candidates if self._passes(candidate.item_id, filters)][:count]

    def popular_items(self, filters: Filters, count: int) -> list[PopularCandidate]:
        """Item có nhiều event nhất trong 38 ngày trước mốc demo."""
        item_ids = self.items_by_popularity(filters)[: count + len(filters.excluded_items)]
        viewed = item_ids[self._items.event_counts[item_ids] > 0].tolist()
        allowed = [item_id for item_id in viewed if item_id not in filters.excluded_items]
        return [PopularCandidate(item_id) for item_id in allowed[:count]]

    def items_by_popularity(self, filters: Filters) -> NDArray[np.int64]:
        """Mọi item thoả danh mục và tồn kho, phổ biến nhất đứng trước; không xét excluded_items."""
        item_ids = self._items.by_popularity
        if filters.in_stock_only:
            item_ids = item_ids[self._items.available[item_ids]]
        if filters.category_id is not None:
            item_ids = item_ids[np.isin(self._items.category_ids[item_ids], self._branches[filters.category_id])]
        return item_ids

    def _fill(self, chosen: list[Candidate], ranked: Iterable[Candidate], filters: Filters, count: int) -> None:
        """Thêm ứng viên đã sắp hạng vào sau danh sách hiện có, bỏ item trùng và item không qua bộ lọc."""
        chosen_ids = {candidate.item_id for candidate in chosen}
        for candidate in ranked:
            if len(chosen) == count:
                return
            if candidate.item_id not in chosen_ids and self._passes(candidate.item_id, filters):
                chosen.append(candidate)

    def _passes(self, item_id: int, filters: Filters) -> bool:
        if item_id in filters.excluded_items:
            return False
        if filters.in_stock_only and not self._items.available[item_id]:
            return False
        return filters.category_id is None or bool(
            np.any(self._branches[filters.category_id] == self._items.category_ids[item_id])
        )
