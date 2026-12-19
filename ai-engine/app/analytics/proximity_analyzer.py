import math
from typing import Any

from app.analytics.risk_models import ProximityMeasurement, RiskConfig
from app.tracking.track_history import compute_center
from app.tracking.tracking_models import TrackRecord


def _get_track_id_bbox_center(
    track: TrackRecord | dict[str, Any],
) -> tuple[int, list[float], tuple[float, float]]:
    if isinstance(track, TrackRecord):
        return track.track_id, list(track.bbox), track.center
    if isinstance(track, dict):
        if "track_id" not in track or track["track_id"] is None:
            raise ValueError("Track is missing 'track_id'")
        if "bbox" not in track or track["bbox"] is None:
            raise ValueError("Track is missing 'bbox'")
        bbox = [float(v) for v in track["bbox"]]
        center = (
            (float(track["center"][0]), float(track["center"][1]))
            if track.get("center") is not None
            else compute_center(bbox)
        )
        return int(track["track_id"]), bbox, center
    raise TypeError("Track must be a TrackRecord or a dictionary")


def calculate_center_distance_px(
    center_a: tuple[float, float],
    center_b: tuple[float, float],
) -> float:
    """Return Euclidean distance in pixels between two object centers."""
    return round(
        math.hypot(center_b[0] - center_a[0], center_b[1] - center_a[1]), 2
    )


def calculate_bbox_gap_px(
    bbox_a: list[float],
    bbox_b: list[float],
) -> float:
    """Return minimum pixel gap between two [x1, y1, x2, y2] boxes (0.0 if overlapping)."""
    dx = max(0.0, max(bbox_a[0] - bbox_b[2], bbox_b[0] - bbox_a[2]))
    dy = max(0.0, max(bbox_a[1] - bbox_b[3], bbox_b[1] - bbox_a[3]))
    return round(math.hypot(dx, dy), 2)


class ProximityAnalyzer:
    """Measures image-space proximity between pairs of tracked objects."""

    def __init__(self, config: RiskConfig | None = None) -> None:
        self.config = config or RiskConfig()

    def measure_pair(
        self,
        track_a: TrackRecord | dict[str, Any],
        track_b: TrackRecord | dict[str, Any],
    ) -> ProximityMeasurement:
        id_a, bbox_a, center_a = _get_track_id_bbox_center(track_a)
        id_b, bbox_b, center_b = _get_track_id_bbox_center(track_b)

        center_dist = calculate_center_distance_px(center_a, center_b)
        bbox_gap = calculate_bbox_gap_px(bbox_a, bbox_b)
        within = (
            center_dist <= self.config.proximity_threshold_px
            or bbox_gap <= self.config.proximity_threshold_px
        )
        return ProximityMeasurement(
            track_id_a=id_a,
            track_id_b=id_b,
            center_distance_px=center_dist,
            bbox_gap_px=bbox_gap,
            is_within_proximity=within,
        )

    def find_proximate_pairs(
        self,
        tracks: list[TrackRecord | dict[str, Any]],
    ) -> list[ProximityMeasurement]:
        proximate: list[ProximityMeasurement] = []
        for i in range(len(tracks)):
            for j in range(i + 1, len(tracks)):
                measurement = self.measure_pair(tracks[i], tracks[j])
                if measurement.is_within_proximity:
                    proximate.append(measurement)
        return proximate
