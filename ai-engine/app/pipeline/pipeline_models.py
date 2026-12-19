"""Models for NAZAR M6.7 end-to-end traffic analytics pipeline.

Note: Produces prototype image-space risk estimates, NOT validated
accident-prediction outputs or automated emergency alerts.
"""

from dataclasses import dataclass, field
from typing import Any

from app.analytics.event_manager import PROTOTYPE_DISCLAIMER, ManagedRiskEvent
from app.analytics.risk_models import RiskEvent
from app.tracking.movement_analyzer import MovementSummary
from app.tracking.tracking_models import TrackRecord


@dataclass(slots=True)
class PipelineConfig:
    """Configuration for TrafficAnalyticsPipeline."""

    persist_events: bool = True
    fail_on_repository_error: bool = False
    prototype_disclaimer: str = PROTOTYPE_DISCLAIMER


@dataclass(slots=True)
class PipelineResult:
    """Structured output from processing a single video frame."""

    frame_index: int
    timestamp: float | None
    detection_count: int
    tracks: list[TrackRecord] = field(default_factory=list)
    movement_summaries: list[MovementSummary] = field(default_factory=list)
    risk_events: list[RiskEvent] = field(default_factory=list)
    managed_events: list[ManagedRiskEvent] = field(default_factory=list)
    persisted_event_ids: list[str] = field(default_factory=list)
    persistence_error: str | None = None
    processing_time_ms: float = 0.0
    prototype_disclaimer: str = PROTOTYPE_DISCLAIMER

    def to_dict(self) -> dict[str, Any]:
        return {
            "frame_index": self.frame_index,
            "timestamp": self.timestamp,
            "detection_count": self.detection_count,
            "tracks": [t.to_dict() for t in self.tracks],
            "movement_summaries": [m.to_dict() for m in self.movement_summaries],
            "risk_events": [r.to_dict() for r in self.risk_events],
            "managed_events": [e.to_dict() for e in self.managed_events],
            "persisted_event_ids": list(self.persisted_event_ids),
            "persistence_error": self.persistence_error,
            "processing_time_ms": self.processing_time_ms,
            "prototype_disclaimer": self.prototype_disclaimer,
        }
