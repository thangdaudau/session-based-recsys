"""Đổi mã item và ứng viên gợi ý thành thứ người xem đọc được: tên, đường dẫn danh mục, câu giải thích."""

from collections.abc import Collection

import numpy as np

from demo_realbased.backend.content_model import ContentCandidate
from demo_realbased.backend.recommender import Candidate
from demo_realbased.backend.schemas import CategoryNode, Item, RecommendationSource, RecommendedItem
from demo_realbased.backend.session_model import SessionCandidate
from demo_realbased.backend.tables import NO_CATEGORY, Tables

UNCATEGORIZED_NAME = "Sản phẩm chưa phân loại"


class Presenter:
    def __init__(self, tables: Tables) -> None:
        self._items = tables.items
        self._categories = tables.categories

    def item(self, item_id: int) -> Item:
        category_id = int(self._items.category_ids[item_id])
        path = self._named_path(category_id)
        price = float(self._items.prices[item_id])
        category_name = self._categories.names[path[-1]] if path else UNCATEGORIZED_NAME
        return Item(
            item_id=item_id,
            name=f"{category_name} #{item_id}",
            category_path=[self._categories.names[ancestor] for ancestor in path],
            category_id=path[-1] if path else None,
            root_category_id=path[0] if path else None,
            available=bool(self._items.available[item_id]),
            price=price if price > 0 else None,
        )

    def recommendation(self, candidate: Candidate, seen_items: Collection[int]) -> RecommendedItem:
        source, explanation = self._explain(candidate)
        return RecommendedItem(
            item=self.item(candidate.item_id),
            source=source,
            explanation=explanation,
            already_seen=candidate.item_id in seen_items,
        )

    def category_tree(self) -> list[CategoryNode]:
        """Các danh mục có tên, nhánh nhiều event đứng trước."""
        categorized = self._items.category_ids != NO_CATEGORY
        category_ids = self._items.category_ids[categorized]
        available = self._items.available[categorized]
        size = max(self._categories.parents) + 1
        item_counts = np.bincount(category_ids, minlength=size)
        in_stock_counts = np.bincount(category_ids[available], minlength=size)
        event_counts = np.bincount(category_ids, weights=self._items.event_counts[categorized], minlength=size)
        nodes: list[CategoryNode] = []
        for category_id, name in self._categories.names.items():
            branch = self._categories.branches[category_id]
            nodes.append(
                CategoryNode(
                    category_id=category_id,
                    parent_id=self._categories.parents[category_id],
                    name=name,
                    item_count=int(item_counts[branch].sum()),
                    in_stock_count=int(in_stock_counts[branch].sum()),
                    event_count=int(event_counts[branch].sum()),
                )
            )
        return sorted(nodes, key=lambda node: node.event_count, reverse=True)

    def _named_path(self, category_id: int) -> list[int]:
        """Từ danh mục gốc xuống category_id, bỏ các danh mục không có tên."""
        path: list[int] = []
        ancestor: int | None = category_id
        while ancestor is not None:
            if ancestor in self._categories.names:
                path.insert(0, ancestor)
            ancestor = self._categories.parents.get(ancestor)
        return path

    def _explain(self, candidate: Candidate) -> tuple[RecommendationSource, str]:
        match candidate:
            case SessionCandidate(sessions_with_item=with_item, neighbor_sessions=total):
                return "session", f"{with_item}/{total} phiên tương tự có sản phẩm này"
            case ContentCandidate(similar_to=similar_to, shared_properties=shared, property_count=total):
                category_ids = self._items.category_ids
                same_category = category_ids[candidate.item_id] == category_ids[similar_to] != NO_CATEGORY
                prefix = "Cùng danh mục, trùng" if same_category else "Trùng"
                return "content", f"{prefix} {shared}/{total} thuộc tính với {self.item(similar_to).name}"
            case _:
                return "popular", "Được xem nhiều trong 38 ngày qua"
