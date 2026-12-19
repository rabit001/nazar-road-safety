from collections import Counter

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.analytics.event_repository import (
    DatabaseUnavailableError,
    InMemoryRiskEventRepository,
    RiskEventRepository,
)
from app.db.mongo import get_mongo_manager
from app.api.schemas import (
    EventStatusLiteral,
    EventStatusUpdateRequest,
    EventStatusUpdateResponse,
    EventSummaryResponse,
    RiskEventListResponse,
    RiskEventResponse,
    RiskLevelLiteral,
)

router = APIRouter(
    prefix="/api/events",
    tags=["Risk Events"],
)

_default_repository = InMemoryRiskEventRepository()


def get_event_repository() -> RiskEventRepository:
    """Dependency provider for RiskEventRepository (overridable in app/tests)."""
    manager = get_mongo_manager()
    if manager.is_configured:
        if manager.repository is not None:
            return manager.repository
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Risk event database is unavailable",
        )
    return _default_repository


@router.get(
    "",
    response_model=RiskEventListResponse,
    summary="List prototype risk events",
    description=(
        "Retrieve paginated, filtered prototype image-space risk events. "
        "Note: This is a prototype risk estimator, not a validated accident-prediction system."
    ),
)
def list_events(
    start_timestamp: float | None = Query(default=None),
    end_timestamp: float | None = Query(default=None),
    risk_level: RiskLevelLiteral | None = Query(default=None),
    event_status: EventStatusLiteral | None = Query(default=None, alias="status"),
    object_class: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    repo: RiskEventRepository = Depends(get_event_repository),
) -> RiskEventListResponse:
    if (
        start_timestamp is not None
        and end_timestamp is not None
        and end_timestamp < start_timestamp
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end_timestamp must be >= start_timestamp",
        )
    try:
        result = repo.list_events(
            start_timestamp=start_timestamp,
            end_timestamp=end_timestamp,
            risk_level=risk_level,
            status=event_status,
            object_class=object_class,
            page=page,
            page_size=page_size,
        )
    except DatabaseUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Risk event database is unavailable",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return RiskEventListResponse(**result)


@router.get(
    "/summary",
    response_model=EventSummaryResponse,
    summary="Summarize prototype risk events",
    description="Return aggregate counts by risk level, status, and object class.",
)
def summarize_events(
    repo: RiskEventRepository = Depends(get_event_repository),
) -> EventSummaryResponse:
    try:
        result = repo.list_events(page=1, page_size=10000)
    except DatabaseUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Risk event database is unavailable",
        ) from exc

    items = result.get("items", [])
    by_risk: Counter[str] = Counter()
    by_status: Counter[str] = Counter()
    by_class: Counter[str] = Counter()

    for item in items:
        by_risk[str(item.get("risk_level", "unknown"))] += 1
        by_status[str(item.get("state", "detected"))] += 1
        for key in ("class_a", "class_b"):
            cls_name = item.get(key)
            if cls_name:
                by_class[str(cls_name)] += 1

    return EventSummaryResponse(
        total_events=len(items),
        by_risk_level=dict(by_risk),
        by_status=dict(by_status),
        by_object_class=dict(by_class),
    )


@router.get(
    "/{event_id}",
    response_model=RiskEventResponse,
    summary="Get risk event details",
)
def get_event(
    event_id: str,
    repo: RiskEventRepository = Depends(get_event_repository),
) -> RiskEventResponse:
    try:
        event = repo.get_event(event_id)
    except DatabaseUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Risk event database is unavailable",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Risk event '{event_id}' not found",
        )
    return RiskEventResponse(**event)


@router.patch(
    "/{event_id}/status",
    response_model=EventStatusUpdateResponse,
    summary="Update risk event status",
)
def update_event_status(
    event_id: str,
    payload: EventStatusUpdateRequest,
    repo: RiskEventRepository = Depends(get_event_repository),
) -> EventStatusUpdateResponse:
    try:
        updated = repo.update_status(event_id, payload.status)
    except DatabaseUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Risk event database is unavailable",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Risk event '{event_id}' not found",
        )
    return EventStatusUpdateResponse(
        event_id=event_id,
        status=payload.status,
        updated=True,
    )
