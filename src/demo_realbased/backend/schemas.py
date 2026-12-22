"""Dữ liệu API trả về cho giao diện."""

from typing import Literal

from pydantic import BaseModel

from demo_realbased.backend.session_store import EventName

type RecommendationSource = Literal["session", "content", "popular"]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    instance: str
    demo_now: int
    """Mốc "hiện tại" của demo, Unix mili giây."""


class CategoryNode(BaseModel):
    category_id: int
    parent_id: int | None
    name: str
    item_count: int
    in_stock_count: int
    event_count: int
    """Số event của cả nhánh trước mốc demo."""


class Item(BaseModel):
    item_id: int
    name: str
    category_path: list[str]
    """Tên danh mục từ gốc xuống; rỗng nếu item chưa phân loại."""
    category_id: int | None
    root_category_id: int | None
    available: bool
    price: float | None


class ItemPage(BaseModel):
    items: list[Item]
    total: int


class RecommendedItem(BaseModel):
    item: Item
    source: RecommendationSource
    explanation: str
    already_seen: bool


class SessionEventView(BaseModel):
    item: Item
    event: EventName


class NewEvent(BaseModel):
    item_id: int
    event: EventName


class ReplaySessionSummary(BaseModel):
    session_id: int
    event_count: int


class ReplayOverview(BaseModel):
    sessions: list[ReplaySessionSummary]
    hit_rate: float
    mean_reciprocal_rank: float
    prediction_count: int
    test_session_count: int


class ReplayStepView(BaseModel):
    recommendations: list[RecommendedItem]
    next_item: Item
    rank: int | None


class ReplaySessionView(BaseModel):
    items: list[Item]
    steps: list[ReplayStepView]
    """steps[t] là gợi ý sau khi khách đã xem items[0..t]."""
    dropped_events: int
