"""Phát lại phiên thật của tập test theo đúng cách đánh giá trong notebook."""

import random
from collections.abc import Iterable
from dataclasses import dataclass

from demo_realbased.backend.session_model import SessionCandidate, SessionModel
from demo_realbased.backend.tables import Session

TOP_K = 20
SAMPLE_SIZE = 200
SAMPLE_SEED = 2015


@dataclass(frozen=True)
class ReplayStep:
    seen_items: list[int]
    recommendations: list[SessionCandidate]
    next_item: int
    rank: int | None
    """Thứ hạng (từ 1) của next_item trong recommendations; None nếu trượt."""


@dataclass(frozen=True)
class ReplayMetrics:
    hit_rate: float
    mean_reciprocal_rank: float
    predictions: int
    sessions: int


class Replay:
    def __init__(
        self, model: SessionModel, train_sessions: dict[int, Session], test_sessions: dict[int, Session]
    ) -> None:
        self._model = model
        self._original_sessions = test_sessions
        train_items = {item_id for session in train_sessions.values() for item_id in session[0]}
        # Như notebook: bỏ event có item chưa từng xuất hiện lúc huấn luyện, phiên còn dưới 2 event thì bỏ
        known_items = {
            session_id: [item_id for item_id in session[0] if item_id in train_items]
            for session_id, session in test_sessions.items()
        }
        self._sessions = {session_id: items for session_id, items in known_items.items() if len(items) >= 2}

    @property
    def session_ids(self) -> list[int]:
        return list(self._sessions)

    def sample(self) -> list[int]:
        """Mẫu ngẫu nhiên cố định, không chọn theo kết quả gợi ý."""
        return random.Random(SAMPLE_SEED).sample(self.session_ids, min(SAMPLE_SIZE, len(self._sessions)))

    def has_session(self, session_id: int) -> bool:
        return session_id in self._sessions

    def items(self, session_id: int) -> list[int]:
        return self._sessions[session_id]

    def dropped_events(self, session_id: int) -> int:
        return len(self._original_sessions[session_id][0]) - len(self._sessions[session_id])

    def steps(self, session_id: int) -> list[ReplayStep]:
        items = self._sessions[session_id]
        return [self._step(items[:length], items[length]) for length in range(1, len(items))]

    def _step(self, seen_items: list[int], next_item: int) -> ReplayStep:
        recommendations = self._model.retrieve_and_score(seen_items)[:TOP_K]
        recommended_ids = [candidate.item_id for candidate in recommendations]
        rank = recommended_ids.index(next_item) + 1 if next_item in recommended_ids else None
        return ReplayStep(seen_items, recommendations, next_item, rank)

    def evaluate(self, session_ids: Iterable[int]) -> ReplayMetrics:
        ranks_by_session = [[step.rank for step in self.steps(session_id)] for session_id in session_ids]
        ranks = [rank for session_ranks in ranks_by_session for rank in session_ranks]
        hits = [rank for rank in ranks if rank is not None]
        return ReplayMetrics(
            hit_rate=len(hits) / len(ranks),
            mean_reciprocal_rank=sum(1 / rank for rank in hits) / len(ranks),
            predictions=len(ranks),
            sessions=len(ranks_by_session),
        )
