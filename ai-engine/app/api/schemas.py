from typing import Any, Literal

from pydantic import BaseModel, Field

from app.analytics.event_manager import PROTOTYPE_DISCLAIMER

EventStatusLiteral = Literal["detected", "active", "resolved"]
RiskLevelLiteral = Literal["unknown", "low", "medium", "high"]


class RiskEventResponse(BaseModel):
    event_id: str
    track_id_a: int
    track_id_b: int
    class_a: str | None = None
    class_b: str | None = None
    state: EventStatusLiteral
    risk_level: RiskLevelLiteral
    first_frame: int
    last_frame: int
    start_timestamp: float | None = None
    last_seen_timestamp: float | None = None
    observation_count: int = 1
    measurements: dict[str, Any] = Field(default_factory=dict)
    evidence_refs: list[dict[str, Any]] = Field(default_factory=list)
    prototype_disclaimer: str = PROTOTYPE_DISCLAIMER


class RiskEventListResponse(BaseModel):
    items: list[RiskEventResponse]
    total: int
    page: int
    page_size: int


class EventStatusUpdateRequest(BaseModel):
    status: EventStatusLiteral


class EventStatusUpdateResponse(BaseModel):
    event_id: str
    status: EventStatusLiteral
    updated: bool


class EventSummaryResponse(BaseModel):
    total_events: int
    by_risk_level: dict[str, int]
    by_status: dict[str, int]
    by_object_class: dict[str, int]
    prototype_disclaimer: str = PROTOTYPE_DISCLAIMER
