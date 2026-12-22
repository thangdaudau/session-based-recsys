"""Content-based: tra bảng item giống nhau về thuộc tính."""

from collections.abc import Sequence
from dataclasses import dataclass

from demo_realbased.backend.tables import ContentTable


@dataclass(frozen=True)
class ContentCandidate:
    item_id: int
    score: float
    similar_to: int
    """Item trong phiên đóng góp nhiều điểm nhất."""
    shared_properties: int
    """Số thuộc tính của similar_to có giá trị trùng với item này."""
    property_count: int
    """Tổng số thuộc tính của similar_to."""


class ContentModel:
    def __init__(self, table: ContentTable) -> None:
        self._table = table

    def similar_items(self, item_id: int) -> list[ContentCandidate]:
        """Các item giống item_id nhất, giống nhất đứng trước."""
        row = self._table.rows.get(item_id)
        if row is None:
            return []
        property_count = int(self._table.property_counts[row])
        neighbors = zip(
            self._table.neighbor_ids[row].tolist(),
            self._table.similarities[row].tolist(),
            self._table.shared_properties[row].tolist(),
            strict=True,
        )
        return [
            ContentCandidate(neighbor_id, similarity, item_id, shared, property_count)
            for neighbor_id, similarity, shared in neighbors
            if neighbor_id >= 0
        ]

    def retrieve_and_score(self, session_items: Sequence[int]) -> list[ContentCandidate]:
        """Điểm của j là tổng w(i) * sim(i, j), với w(i) = vị trí cuối của i chia độ dài phiên."""
        weights = {item_id: position / len(session_items) for position, item_id in enumerate(session_items, start=1)}
        scores: dict[int, float] = {}
        strongest: dict[int, tuple[float, ContentCandidate]] = {}
        for item_id, weight in weights.items():
            for candidate in self.similar_items(item_id):
                contribution = weight * candidate.score
                scores[candidate.item_id] = scores.get(candidate.item_id, 0.0) + contribution
                if candidate.item_id not in strongest or contribution > strongest[candidate.item_id][0]:
                    strongest[candidate.item_id] = (contribution, candidate)
        ranked = sorted(scores.items(), key=lambda item_score: item_score[1], reverse=True)
        return [
            ContentCandidate(item_id, score, main.similar_to, main.shared_properties, main.property_count)
            for item_id, score in ranked
            for main in (strongest[item_id][1],)
        ]
