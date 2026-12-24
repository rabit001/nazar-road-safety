"""Risk event lifecycle management for NAZAR M6.4.

Note: Manages prototype image-space risk events, NOT validated
accident-prediction outputs.
"""

from dataclasses import dataclass, field
import math
from typing import Any

from app.analytics.evidence_manager import EvidenceManager
from app.analytics.risk_models import RiskEvent

PROTOTYPE_DISCLAIMER = (
    "Prototype image-space risk estimator; not a validated accident-prediction system."
)
_RISK_RANK = {"unknown": 0, "low": 1, "medium": 2, "high": 3}


@dataclass(slots=True)
class EventManagerConfig:
    """Configuration for risk event grouping, resolution, and retention."""

    resolve_after_missed_frames: int = 5
    max_retained_events: int = 100
    retention_seconds: float | None = None

    def __post_init__(self) -> None:
        if self.resolve_after_missed_frames <= 0:
            raise ValueError("resolve_after_missed_frames must be greater than zero")
        if self.max_retained_events <= 0:
            raise ValueError("max_retained_events must be greater than zero")
        if self.retention_seconds is not None and self.retention_seconds < 0:
            raise ValueError("retention_seconds must be non-negative")


@dataclass(slots=True)
class ManagedRiskEvent:
    """Lifecycle-managed risk event grouping consecutive observations."""

    event_id: str
    track_id_a: int
    track_id_b: int
    class_a: str | None
    class_b: str | None
    state: str
    risk_level: str
    first_frame: int
    last_frame: int
    start_timestamp: float | None
    last_seen_timestamp: float | None
    observation_count: int = 1
    measurements: dict[str, Any] = field(default_factory=dict)
    evidence_refs: list[dict[str, Any]] = field(default_factory=list)
    prototype_disclaimer: str = PROTOTYPE_DISCLAIMER

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "track_id_a": self.track_id_a,
            "track_id_b": self.track_id_b,
            "class_a": self.class_a,
            "class_b": self.class_b,
            "state": self.state,
            "risk_level": self.risk_level,
            "first_frame": self.first_frame,
            "last_frame": self.last_frame,
            "start_timestamp": self.start_timestamp,
            "last_seen_timestamp": self.last_seen_timestamp,
            "observation_count": self.observation_count,
            "measurements": dict(self.measurements),
            "evidence_refs": list(self.evidence_refs),
            "prototype_disclaimer": self.prototype_disclaimer,
        }


def _sanitize_timestamp(ts: float | None) -> float | None:
    if ts is None:
        return None
    val = float(ts)
    return val if math.isfinite(val) else None


class RiskEventManager:
    """Groups, updates, resolves, and retains prototype risk events."""

    def __init__(
        self,
        config: EventManagerConfig | None = None,
        evidence_manager: EvidenceManager | None = None,
    ) -> None:
        self.config = config or EventManagerConfig()
        self.evidence_manager = evidence_manager or EvidenceManager()
        self._events: dict[str, ManagedRiskEvent] = {}
        self._active_by_pair: dict[tuple[int, int], str] = {}
        self._counter = 0
        self.total_events_created: int = 0
        self.total_events_updated: int = 0
        self.total_events_resolved: int = 0
        self.total_events_evicted: int = 0
        self._last_dirty_ids: list[str] = []

    def _next_event_id(self) -> str:
        self._counter += 1
        return f"evt_{self._counter:06d}"

    def ingest(
        self,
        risk_events: list[RiskEvent],
        frame_index: int,
        timestamp: float | None = None,
        class_map: dict[int, str] | None = None,
        frame_path: str | None = None,
    ) -> list[ManagedRiskEvent]:
        if frame_index < 0:
            raise ValueError("frame_index must be non-negative")

        clean_ts = _sanitize_timestamp(timestamp)
        seen_event_ids: set[str] = set()
        self._last_dirty_ids = []

        for raw in risk_events:
            pair_key = (
                min(raw.track_id_a, raw.track_id_b),
                max(raw.track_id_a, raw.track_id_b),
            )
            event_ts = _sanitize_timestamp(raw.timestamp) or clean_ts
            existing_id = self._active_by_pair.get(pair_key)

            if existing_id is not None and existing_id in self._events:
                managed = self._events[existing_id]
                managed.state = "active"
                managed.last_frame = frame_index
                if event_ts is not None:
                    managed.last_seen_timestamp = event_ts
                managed.observation_count += 1
                if _RISK_RANK.get(raw.risk_level, 0) >= _RISK_RANK.get(
                    managed.risk_level, 0
                ):
                    managed.risk_level = raw.risk_level
                managed.measurements = {
                    "center_distance_px": raw.center_distance_px,
                    "bbox_gap_px": raw.bbox_gap_px,
                    "ttc_seconds": raw.ttc_seconds,
                    "trajectories_intersect": raw.trajectories_intersect,
                    "evidence": dict(raw.evidence),
                }
                self.evidence_manager.record(
                    managed.event_id, frame_index, event_ts, frame_path
                )
                managed.evidence_refs = [
                    r.to_dict()
                    for r in self.evidence_manager.get_references(managed.event_id)
                ]
                self.total_events_updated += 1
                self._last_dirty_ids.append(managed.event_id)
                seen_event_ids.add(managed.event_id)
            else:
                event_id = self._next_event_id()
                self.evidence_manager.record(
                    event_id, frame_index, event_ts, frame_path
                )
                managed = ManagedRiskEvent(
                    event_id=event_id,
                    track_id_a=pair_key[0],
                    track_id_b=pair_key[1],
                    class_a=class_map.get(pair_key[0]) if class_map else None,
                    class_b=class_map.get(pair_key[1]) if class_map else None,
                    state="detected",
                    risk_level=raw.risk_level,
                    first_frame=frame_index,
                    last_frame=frame_index,
                    start_timestamp=event_ts,
                    last_seen_timestamp=event_ts,
                    observation_count=1,
                    measurements={
                        "center_distance_px": raw.center_distance_px,
                        "bbox_gap_px": raw.bbox_gap_px,
                        "ttc_seconds": raw.ttc_seconds,
                        "trajectories_intersect": raw.trajectories_intersect,
                        "evidence": dict(raw.evidence),
                    },
                    evidence_refs=[
                        r.to_dict()
                        for r in self.evidence_manager.get_references(event_id)
                    ],
                )
                self._events[event_id] = managed
                self._active_by_pair[pair_key] = event_id
                self.total_events_created += 1
                self._last_dirty_ids.append(event_id)
                seen_event_ids.add(event_id)

        self._resolve_stale_events(frame_index, seen_event_ids)
        self._apply_retention(clean_ts)
        return self.get_all_events()

    def _resolve_stale_events(
        self, frame_index: int, seen_event_ids: set[str]
    ) -> None:
        to_deactivate: list[tuple[int, int]] = []
        for pair_key, event_id in self._active_by_pair.items():
            if event_id in seen_event_ids:
                continue
            managed = self._events.get(event_id)
            if managed is None:
                to_deactivate.append(pair_key)
                continue
            if (frame_index - managed.last_frame) >= self.config.resolve_after_missed_frames:
                if managed.state != "resolved":
                    managed.state = "resolved"
                    self.total_events_resolved += 1
                    self._last_dirty_ids.append(managed.event_id)
                to_deactivate.append(pair_key)

        for pair_key in to_deactivate:
            self._active_by_pair.pop(pair_key, None)

    def _apply_retention(self, current_ts: float | None) -> None:
        if self.config.retention_seconds is not None and current_ts is not None:
            expired = [
                eid
                for eid, ev in self._events.items()
                if ev.state == "resolved"
                and ev.last_seen_timestamp is not None
                and (current_ts - ev.last_seen_timestamp) > self.config.retention_seconds
            ]
            for eid in expired:
                if self._events.pop(eid, None) is not None:
                    self.total_events_evicted += 1
                self.evidence_manager.remove_event(eid)

        if len(self._events) > self.config.max_retained_events:
            excess = len(self._events) - self.config.max_retained_events
            resolved_ids = [
                eid for eid, ev in self._events.items() if ev.state == "resolved"
            ]
            for eid in resolved_ids[:excess]:
                if self._events.pop(eid, None) is not None:
                    self.total_events_evicted += 1
                self.evidence_manager.remove_event(eid)

    def get_event(self, event_id: str) -> ManagedRiskEvent | None:
        return self._events.get(event_id)

    def get_active_events(self) -> list[ManagedRiskEvent]:
        return [
            ev
            for ev in self._events.values()
            if ev.state in ("detected", "active")
        ]

    def get_all_events(self) -> list[ManagedRiskEvent]:
        return list(self._events.values())

    def get_last_dirty_events(self) -> list[ManagedRiskEvent]:
        return [
            self._events[eid]
            for eid in dict.fromkeys(self._last_dirty_ids)
            if eid in self._events
        ]

    @property
    def current_retained_events(self) -> int:
        return len(self._events)

    @property
    def active_events(self) -> int:
        return len(self.get_active_events())

    @property
    def resolved_events(self) -> int:
        return sum(1 for ev in self._events.values() if ev.state == "resolved")

    def get_lifecycle_metrics(self) -> dict[str, int]:
        return {
            "total_events_created": self.total_events_created,
            "total_events_updated": self.total_events_updated,
            "total_events_resolved": self.total_events_resolved,
            "total_events_evicted": self.total_events_evicted,
            "current_retained_events": self.current_retained_events,
            "active_events": self.active_events,
            "resolved_events": self.resolved_events,
        }

    def clear(self) -> None:
        self._events.clear()
        self._active_by_pair.clear()
        self.evidence_manager.clear()
