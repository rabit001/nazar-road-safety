import math
from typing import Any

from app.analytics.risk_models import RiskConfig, TTCEstimate
from app.tracking.track_history import compute_center
from app.tracking.tracking_models import TrackRecord
from app.tracking.trajectory import is_valid_timestamp_pair


def _extract_recent_velocity(
    track: TrackRecord | dict[str, Any],
    min_observations: int,
) -> tuple[tuple[float, float] | None, tuple[float, float] | None, str | None]:
    """Return (latest_center, (vx, vy) px/s, error_reason)."""
    if isinstance(track, TrackRecord):
        history = [
            {"timestamp": pt.timestamp, "center": pt.center, "bbox": pt.bbox}
            for pt in track.history
        ]
    elif isinstance(track, dict):
        history = track.get("history", [])
    else:
        raise TypeError("Track must be a TrackRecord or a dictionary")

    if len(history) < min_observations:
        return None, None, "insufficient_history"

    p1 = history[-2]
    p2 = history[-1]
    ts1 = float(p1.get("timestamp", math.nan))
    ts2 = float(p2.get("timestamp", math.nan))
    if not is_valid_timestamp_pair(ts1, ts2):
        return None, None, "invalid_timestamps"

    c1 = tuple(p1["center"]) if p1.get("center") is not None else compute_center(p1["bbox"])
    c2 = tuple(p2["center"]) if p2.get("center") is not None else compute_center(p2["bbox"])

    dt = ts2 - ts1
    vx = (float(c2[0]) - float(c1[0])) / dt
    vy = (float(c2[1]) - float(c1[1])) / dt
    return (float(c2[0]), float(c2[1])), (vx, vy), None


class TTCEstimator:
    """Prototype image-space Time-to-Collision (TTC) estimator."""

    def __init__(self, config: RiskConfig | None = None) -> None:
        self.config = config or RiskConfig()

    def estimate(
        self,
        track_a: TrackRecord | dict[str, Any],
        track_b: TrackRecord | dict[str, Any],
    ) -> TTCEstimate:
        center_a, vel_a, err_a = _extract_recent_velocity(
            track_a, self.config.min_observations
        )
        if err_a is not None or center_a is None or vel_a is None:
            return TTCEstimate(
                available=False,
                ttc_seconds=None,
                closing_speed_px_per_sec=None,
                reason=err_a or "insufficient_history",
            )

        center_b, vel_b, err_b = _extract_recent_velocity(
            track_b, self.config.min_observations
        )
        if err_b is not None or center_b is None or vel_b is None:
            return TTCEstimate(
                available=False,
                ttc_seconds=None,
                closing_speed_px_per_sec=None,
                reason=err_b or "insufficient_history",
            )

        rx = center_b[0] - center_a[0]
        ry = center_b[1] - center_a[1]
        distance = math.hypot(rx, ry)

        if distance == 0.0:
            return TTCEstimate(
                available=True,
                ttc_seconds=0.0,
                closing_speed_px_per_sec=0.0,
                reason="centers_coincident",
            )

        rvx = vel_b[0] - vel_a[0]
        rvy = vel_b[1] - vel_a[1]
        closing_speed = -(rx * rvx + ry * rvy) / distance

        if closing_speed < self.config.min_closing_speed_px_per_sec:
            return TTCEstimate(
                available=False,
                ttc_seconds=None,
                closing_speed_px_per_sec=round(closing_speed, 2),
                reason="not_approaching_or_parallel",
            )

        ttc = round(distance / closing_speed, 3)
        return TTCEstimate(
            available=True,
            ttc_seconds=ttc,
            closing_speed_px_per_sec=round(closing_speed, 2),
            reason="approaching_relative_motion",
        )
