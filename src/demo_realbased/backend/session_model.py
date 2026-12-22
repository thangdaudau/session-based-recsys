"""WSKNN: tìm các phiên quá khứ giống phiên hiện tại rồi chấm điểm mọi item trong các phiên đó."""

from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, cast

from wsknn.model.wsknn import WSKNN  # pyright: ignore[reportMissingTypeStubs]

from demo_realbased.backend.tables import Session

NEIGHBOR_SESSIONS = 100
SAMPLED_SESSIONS = 1000

type ScoredSession = tuple[int, float]


@dataclass(frozen=True)
class SessionCandidate:
    item_id: int
    score: float
    sessions_with_item: int
    """Số phiên hàng xóm có chứa item này."""
    neighbor_sessions: int
    """Tổng số phiên hàng xóm tìm được."""


class SessionModel:
    """Cấu hình giống hệt mô hình được chọn trong notebook đánh giá."""

    def __init__(self, train_sessions: dict[int, Session]) -> None:
        # Thư viện không có type hint, nên mọi kiểu động dừng lại ở đây
        library_model: Any = WSKNN(
            number_of_neighbors=NEIGHBOR_SESSIONS,
            sampling_strategy="recent",
            sample_size=SAMPLED_SESSIONS,
            weighting_func="linear",
            ranking_strategy="inv",
            return_events_from_session=True,
        )
        library_model.fit(train_sessions)
        # recommend() của thư viện chỉ trả về item; cần thêm các phiên hàng xóm để giải thích,
        # nên gọi thẳng hai bước bên trong nó
        self._find_neighbors = cast(Callable[[Session], list[ScoredSession]], library_model._nearest_neighbors)
        self._rank_items = cast(
            Callable[[list[ScoredSession], Session], list[tuple[int, float]]], library_model._rank_items
        )
        self._train_sessions = train_sessions

    def retrieve_and_score(self, session_items: Sequence[int]) -> list[SessionCandidate]:
        """Mọi item của các phiên hàng xóm, điểm cao đứng trước."""
        session: Session = (list(session_items), [], [], [])
        neighbors = self._find_neighbors(session)
        if not neighbors:
            return []
        ranked = sorted(self._rank_items(neighbors, session), key=lambda item_score: item_score[1], reverse=True)
        sessions_with_item = Counter(
            item_id for session_id, _ in neighbors for item_id in set(self._train_sessions[session_id][0])
        )
        return [
            SessionCandidate(item_id, score, sessions_with_item[item_id], len(neighbors)) for item_id, score in ranked
        ]
