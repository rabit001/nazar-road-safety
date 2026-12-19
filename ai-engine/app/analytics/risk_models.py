"""Prototype near-miss risk models for NAZAR M6.3.

Note: This module is a prototype image-space risk estimator, NOT a validated
accident-prediction system. All distances and velocities are in image-space
pixels unless camera calibration is explicitly added in a future milestone.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class RiskConfig:
    """Configurable thresholds for proximity, TTC, and conflict risk analysis."""

    proximity_threshold_px: float = 120.0
    close_proximity_px: float = 60.0
    ttc_high_risk_sec: float = 1.5
    ttc_medium_risk_sec: float = 3.0
    min_closing_speed_px_per_sec: float = 5.0
    min_observations: int = 2
    cooldown_frames: int = 10
    cooldown_seconds: float | None = None

    def __post_init__(self) -> None:
        if self.proximity_threshold_px <= 0:
            raise ValueError("proximity_threshold_px must be greater than zero")
        if self.close_proximity_px <= 0 or self.close_proximity_px > self.proximity_threshold_px:
            raise ValueError("close_proximity_px must be in (0, proximity_threshold_px]")
        if self.ttc_high_risk_sec <= 0:
            raise ValueError("ttc_high_risk_sec must be greater than zero")
        if self.ttc_medium_risk_sec < self.ttc_high_risk_sec:
            raise ValueError("ttc_medium_risk_sec must be >= ttc_high_risk_sec")
        if self.min_closing_speed_px_per_sec < 0:
            raise ValueError("min_closing_speed_px_per_sec must be non-negative")
        if self.min_observations < 2:
            raise ValueError("min_observations must be at least 2")
        if self.cooldown_frames < 0:
            raise ValueError("cooldown_frames must be non-negative")
        if self.cooldown_seconds is not None and self.cooldown_seconds < 0:
            raise ValueError("cooldown_seconds must be non-negative")


@dataclass(slots=True)
class ProximityMeasurement:
    """Image-space proximity measurement between two tracked objects."""

    track_id_a: int
    track_id_b: int
    center_distance_px: float
    bbox_gap_px: float
    is_within_proximity: bool


@dataclass(slots=True)
class TTCEstimate:
    """Time-to-collision (TTC) estimate in image space, or explicit unavailability."""

    available: bool
    ttc_seconds: float | None
    closing_speed_px_per_sec: float | None
    reason: str


@dataclass(slots=True)
class RiskEvent:
    """Structured prototype near-miss risk event with supporting evidence."""

    event_id: str
    track_id_a: int
    track_id_b: int
    frame_index: int
    timestamp: float | None
    risk_level: str
    center_distance_px: float
    bbox_gap_px: float
    ttc_seconds: float | None
    trajectories_intersect: bool
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "track_id_a": self.track_id_a,
            "track_id_b": self.track_id_b,
            "frame_index": self.frame_index,
            "timestamp": self.timestamp,
            "risk_level": self.risk_level,
            "center_distance_px": self.center_distance_px,
            "bbox_gap_px": self.bbox_gap_px,
            "ttc_seconds": self.ttc_seconds,
            "trajectories_intersect": self.trajectories_intersect,
            "evidence": dict(self.evidence),
        }
