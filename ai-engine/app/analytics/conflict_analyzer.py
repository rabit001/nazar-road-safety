"""Prototype conflict and near-miss analyzer for NAZAR M6.3.

Note: This is a prototype image-space risk estimator, NOT a validated
accident-prediction system.
"""

from typing import Any

from app.analytics.proximity_analyzer import ProximityAnalyzer
from app.analytics.risk_models import RiskConfig, RiskEvent
from app.analytics.ttc_estimator import TTCEstimator
from app.tracking.track_history import compute_center
from app.tracking.tracking_models import TrackRecord


def _orientation(
    p: tuple[float, float],
    q: tuple[float, float],
    r: tuple[float, float],
) -> int:
    val = (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1])
    if abs(val) < 1e-9:
        return 0
    return 1 if val > 0 else 2


def _on_segment(
    p: tuple[float, float],
    q: tuple[float, float],
    r: tuple[float, float],
) -> bool:
    return (
        min(p[0], r[0]) <= q[0] <= max(p[0], r[0])
        and min(p[1], r[1]) <= q[1] <= max(p[1], r[1])
    )


def segments_intersect(
    p1: tuple[float, float],
    p2: tuple[float, float],
    q1: tuple[float, float],
    q2: tuple[float, float],
) -> bool:
    """Return True if 2D line segments p1-p2 and q1-q2 intersect."""
    o1 = _orientation(p1, p2, q1)
    o2 = _orientation(p1, p2, q2)
    o3 = _orientation(q1, q2, p1)
    o4 = _orientation(q1, q2, p2)

    if o1 != o2 and o3 != o4:
        return True
    if o1 == 0 and _on_segment(p1, q1, p2):
        return True
    if o2 == 0 and _on_segment(p1, q2, p2):
        return True
    if o3 == 0 and _on_segment(q1, p1, q2):
        return True
    if o4 == 0 and _on_segment(q1, p2, q2):
        return True
    return False


def _extract_centers(track: TrackRecord | dict[str, Any]) -> list[tuple[float, float]]:
    if isinstance(track, TrackRecord):
        return [pt.center for pt in track.history]
    if isinstance(track, dict):
        history = track.get("history", [])
        centers: list[tuple[float, float]] = []
        for pt in history:
            if pt.get("center") is not None:
                centers.append((float(pt["center"][0]), float(pt["center"][1])))
            elif pt.get("bbox") is not None:
                centers.append(compute_center(pt["bbox"]))
        return centers
    raise TypeError("Track must be a TrackRecord or a dictionary")


def _trajectories_intersect(
    track_a: TrackRecord | dict[str, Any],
    track_b: TrackRecord | dict[str, Any],
) -> bool:
    centers_a = _extract_centers(track_a)
    centers_b = _extract_centers(track_b)
    if len(centers_a) < 2 or len(centers_b) < 2:
        return False

    for i in range(1, len(centers_a)):
        for j in range(1, len(centers_b)):
            if segments_intersect(
                centers_a[i - 1],
                centers_a[i],
                centers_b[j - 1],
                centers_b[j],
            ):
                return True
    return False


class ConflictAnalyzer:
    """Evaluates pairs of tracks for near-miss risk with cooldown suppression."""

    def __init__(self, config: RiskConfig | None = None) -> None:
        self.config = config or RiskConfig()
        self.proximity_analyzer = ProximityAnalyzer(self.config)
        self.ttc_estimator = TTCEstimator(self.config)
        self._last_event_by_pair: dict[tuple[int, int], tuple[int, float | None]] = {}
        self._event_counter = 0

    def _is_in_cooldown(
        self,
        pair_key: tuple[int, int],
        frame_index: int,
        timestamp: float | None,
    ) -> bool:
        last = self._last_event_by_pair.get(pair_key)
        if last is None:
            return False
        last_frame, last_ts = last
        if self.config.cooldown_seconds is not None and timestamp is not None and last_ts is not None:
            return (timestamp - last_ts) < self.config.cooldown_seconds
        return (frame_index - last_frame) < self.config.cooldown_frames

    def _classify_risk(
        self,
        within_proximity: bool,
        center_distance_px: float,
        ttc_available: bool,
        ttc_seconds: float | None,
        ttc_reason: str,
        intersecting: bool,
    ) -> tuple[str, str]:
        if not ttc_available and ttc_reason in ("insufficient_history", "invalid_timestamps"):
            if not within_proximity and not intersecting:
                return "low", "no_conflict_detected"
            return "unknown", f"ttc_unavailable:{ttc_reason}"

        approaching = ttc_available and ttc_seconds is not None
        if approaching and ttc_seconds is not None:
            if ttc_seconds <= self.config.ttc_high_risk_sec and (
                within_proximity or intersecting
            ):
                return "high", "approaching_with_short_ttc"
            if ttc_seconds <= self.config.ttc_medium_risk_sec and (
                within_proximity or intersecting
            ):
                return "medium", "approaching_with_moderate_ttc"

        if intersecting and within_proximity:
            return "medium", "intersecting_trajectories_within_proximity"

        if within_proximity and center_distance_px <= self.config.close_proximity_px:
            # Simple proximity alone is never classified as a confirmed near-miss
            return "low", "close_proximity_without_approaching_motion"

        if within_proximity:
            return "low", "proximity_only"

        return "low", "no_conflict_detected"

    def analyze_frame(
        self,
        tracks: list[TrackRecord | dict[str, Any]],
        frame_index: int,
        timestamp: float | None = None,
    ) -> list[RiskEvent]:
        """Analyze all track pairs in a frame and return non-suppressed RiskEvents."""
        if frame_index < 0:
            raise ValueError("frame_index must be non-negative")

        events: list[RiskEvent] = []
        for i in range(len(tracks)):
            for j in range(i + 1, len(tracks)):
                proximity = self.proximity_analyzer.measure_pair(tracks[i], tracks[j])
                ttc = self.ttc_estimator.estimate(tracks[i], tracks[j])
                intersecting = _trajectories_intersect(tracks[i], tracks[j])

                risk_level, reason = self._classify_risk(
                    within_proximity=proximity.is_within_proximity,
                    center_distance_px=proximity.center_distance_px,
                    ttc_available=ttc.available,
                    ttc_seconds=ttc.ttc_seconds,
                    ttc_reason=ttc.reason,
                    intersecting=intersecting,
                )

                if risk_level == "low" and reason == "no_conflict_detected":
                    continue

                pair_key = (
                    min(proximity.track_id_a, proximity.track_id_b),
                    max(proximity.track_id_a, proximity.track_id_b),
                )
                if self._is_in_cooldown(pair_key, frame_index, timestamp):
                    continue

                self._last_event_by_pair[pair_key] = (frame_index, timestamp)
                self._event_counter += 1
                events.append(
                    RiskEvent(
                        event_id=f"risk_{self._event_counter:06d}",
                        track_id_a=pair_key[0],
                        track_id_b=pair_key[1],
                        frame_index=frame_index,
                        timestamp=timestamp,
                        risk_level=risk_level,
                        center_distance_px=proximity.center_distance_px,
                        bbox_gap_px=proximity.bbox_gap_px,
                        ttc_seconds=ttc.ttc_seconds,
                        trajectories_intersect=intersecting,
                        evidence={
                            "reason": reason,
                            "ttc_available": ttc.available,
                            "ttc_reason": ttc.reason,
                            "closing_speed_px_per_sec": ttc.closing_speed_px_per_sec,
                            "within_proximity": proximity.is_within_proximity,
                            "prototype_disclaimer": (
                                "Image-space prototype estimate; not calibrated "
                                "for real-world distance or accident prediction."
                            ),
                        },
                    )
                )

        return events

    def reset(self) -> None:
        self._last_event_by_pair.clear()
        self._event_counter = 0
