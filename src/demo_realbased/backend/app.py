"""API của máy phục vụ gợi ý."""

import json
import secrets
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, cast

from fastapi import APIRouter, Cookie, Depends, FastAPI, HTTPException, Query, Request, Response

from demo_realbased.backend.event_log import EventLog
from demo_realbased.backend.presenter import Presenter
from demo_realbased.backend.publish_tables import METRICS_FILE
from demo_realbased.backend.recommender import Filters, Recommender
from demo_realbased.backend.replay import Replay, ReplayMetrics
from demo_realbased.backend.schemas import (
    CategoryNode,
    HealthResponse,
    Item,
    ItemPage,
    NewEvent,
    RecommendedItem,
    ReplayOverview,
    ReplaySessionSummary,
    ReplaySessionView,
    ReplayStepView,
    SessionEventView,
)
from demo_realbased.backend.session_model import SessionModel
from demo_realbased.backend.session_store import SessionEvent, SessionStore
from demo_realbased.backend.tables import Tables, current_tables_folder, load_tables

SESSION_COOKIE = "session_id"


@dataclass(frozen=True)
class Services:
    instance: str
    tables: Tables
    recommender: Recommender
    presenter: Presenter
    replay: Replay
    replay_metrics: ReplayMetrics
    sessions: SessionStore
    event_log: EventLog


def load_services(data_folder: Path, instance: str) -> Services:
    folder = current_tables_folder(data_folder)
    tables = load_tables(folder)
    session_model = SessionModel(tables.train_sessions)
    return Services(
        instance=instance,
        tables=tables,
        recommender=Recommender(tables, session_model),
        presenter=Presenter(tables),
        replay=Replay(session_model, tables.train_sessions, tables.test_sessions),
        replay_metrics=ReplayMetrics(**json.loads((folder / METRICS_FILE).read_text(encoding="utf-8"))),
        sessions=SessionStore(),
        event_log=EventLog(data_folder / "event_log" / f"{instance}.csv"),
    )


def get_services(request: Request) -> Services:
    return cast(Services, request.app.state.services)


def read_filters(
    services: Annotated[Services, Depends(get_services)], category_id: int | None = None, in_stock_only: bool = False
) -> Filters:
    if category_id is not None and category_id not in services.tables.categories.branches:
        raise HTTPException(404, "Không có danh mục này")
    return Filters(category_id=category_id, in_stock_only=in_stock_only)


def check_item(services: Services, item_id: int) -> None:
    exists = services.tables.items.exists
    if not (0 <= item_id < len(exists) and exists[item_id]):
        raise HTTPException(404, "Không có sản phẩm này")


type ServicesDep = Annotated[Services, Depends(get_services)]
type FiltersDep = Annotated[Filters, Depends(read_filters)]
type SessionId = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]
type Count = Annotated[int, Query(ge=1, le=50)]

router = APIRouter(prefix="/api")


@router.get("/health")
def read_health(services: ServicesDep) -> HealthResponse:
    return HealthResponse(status="ok", instance=services.instance, demo_now=services.tables.demo_now)


@router.get("/categories")
def read_categories(services: ServicesDep) -> list[CategoryNode]:
    return services.presenter.category_tree()


@router.get("/items")
def read_items(
    services: ServicesDep, filters: FiltersDep, offset: Annotated[int, Query(ge=0)] = 0, count: Count = 24
) -> ItemPage:
    """Item theo bộ lọc, phổ biến nhất đứng trước."""
    item_ids = services.recommender.items_by_popularity(filters)
    page = item_ids[offset : offset + count].tolist()
    return ItemPage(items=[services.presenter.item(item_id) for item_id in page], total=len(item_ids))


@router.get("/items/{item_id}")
def read_item(services: ServicesDep, item_id: int) -> Item:
    check_item(services, item_id)
    return services.presenter.item(item_id)


@router.get("/items/{item_id}/similar")
def read_similar_items(
    services: ServicesDep, filters: FiltersDep, item_id: int, count: Count = 8
) -> list[RecommendedItem]:
    check_item(services, item_id)
    candidates = services.recommender.similar_items(item_id, filters, count)
    return [services.presenter.recommendation(candidate, seen_items=()) for candidate in candidates]


@router.post("/session", status_code=204)
def start_session(response: Response) -> None:
    """Khách đồng ý cá nhân hoá: cấp mã phiên. Trạng thái phiên chỉ được tạo khi có sự kiện đầu tiên."""
    # events.csv dùng mã khách là số nguyên, nên mã phiên cũng là số để log cùng định dạng
    response.set_cookie(SESSION_COOKIE, str(secrets.randbits(63)), httponly=True, samesite="lax")


@router.delete("/session", status_code=204)
def end_session(services: ServicesDep, response: Response, session_id: SessionId = None) -> None:
    if session_id is not None:
        services.sessions.delete(session_id)
    response.delete_cookie(SESSION_COOKIE)


@router.get("/session/events")
def read_session_events(services: ServicesDep, session_id: SessionId = None) -> list[SessionEventView]:
    events = services.sessions.events(session_id) if session_id is not None else []
    return [SessionEventView(item=services.presenter.item(event.item_id), event=event.event) for event in events]


@router.post("/session/events", status_code=204)
def add_session_event(services: ServicesDep, new_event: NewEvent, session_id: SessionId = None) -> None:
    if session_id is None or not session_id.isdecimal():
        raise HTTPException(409, "Chưa có phiên: khách chưa đồng ý cá nhân hoá")
    check_item(services, new_event.item_id)
    event = SessionEvent(new_event.item_id, new_event.event)
    services.sessions.add_event(session_id, event)
    services.event_log.write(session_id, event)


@router.get("/session/recommendations")
def read_recommendations(
    services: ServicesDep,
    filters: FiltersDep,
    session_id: SessionId = None,
    current_item: int | None = None,
    count: Count = 20,
) -> list[RecommendedItem]:
    """Gợi ý tiếp theo trong phiên; chưa có phiên thì là hàng phổ biến. current_item không tự gợi ý lại chính nó."""
    events = services.sessions.events(session_id) if session_id is not None else []
    session_items = [event.item_id for event in events]
    if current_item is not None:
        filters = Filters(filters.category_id, filters.in_stock_only, excluded_items=frozenset({current_item}))
    candidates = services.recommender.recommend_next(session_items, filters, count)
    return [services.presenter.recommendation(candidate, seen_items=session_items) for candidate in candidates]


@router.get("/replay")
def read_replay_overview(services: ServicesDep) -> ReplayOverview:
    metrics = services.replay_metrics
    return ReplayOverview(
        sessions=[
            ReplaySessionSummary(session_id=session_id, event_count=len(services.replay.items(session_id)))
            for session_id in services.replay.sample()
        ],
        hit_rate=metrics.hit_rate,
        mean_reciprocal_rank=metrics.mean_reciprocal_rank,
        prediction_count=metrics.predictions,
        test_session_count=metrics.sessions,
    )


@router.get("/replay/{replay_session_id}")
def read_replay_session(services: ServicesDep, replay_session_id: int) -> ReplaySessionView:
    replay, presenter = services.replay, services.presenter
    if not replay.has_session(replay_session_id):
        raise HTTPException(404, "Không có phiên này trong tập test")
    return ReplaySessionView(
        items=[presenter.item(item_id) for item_id in replay.items(replay_session_id)],
        steps=[
            ReplayStepView(
                recommendations=[presenter.recommendation(c, seen_items=step.seen_items) for c in step.recommendations],
                next_item=presenter.item(step.next_item),
                rank=step.rank,
            )
            for step in replay.steps(replay_session_id)
        ],
        dropped_events=replay.dropped_events(replay_session_id),
    )


def create_app(data_folder: Path, instance: str) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        app.state.services = load_services(data_folder, instance)
        yield

    app = FastAPI(title="Demo gợi ý theo phiên", lifespan=lifespan)
    app.include_router(router)

    @app.middleware("http")
    async def name_instance(  # pyright: ignore[reportUnusedFunction] -- FastAPI gọi qua decorator
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        response.headers["X-Served-By"] = instance
        return response

    return app
