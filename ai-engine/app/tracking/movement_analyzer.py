from dataclasses import dataclass
import math
from typing import Any

from app.tracking.track_history import compute_center
from app.tracking.tracking_models import TrackRecord
from app.tracking.trajectory import (
    TrajectoryConfig,
    calculate_displacement_and_direction,
    is_valid_timestamp_pair,
)


@dataclass(slots=True)
class MovementSummary:
    """Movement and trajectory metrics for a single tracked object (in pixels)."""

    track_id: int
    center: tuple[float, float] | None
    displacement_px: float
    total_distance_px: float
    velocity_px_per_sec: float | None
    direction_deg: float | None
    is_stationary: bool
    sudden_direction_change: bool
    angle_delta_deg: float | None
    observation_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "track_id": self.track_id,
            "center": list(self.center) if self.center is not None else None,
            "displacement_px": self.displacement_px,
            "total_distance_px": self.total_distance_px,
            "velocity_px_per_sec": self.velocity_px_per_sec,
            "direction_deg": self.direction_deg,
            "is_stationary": self.is_stationary,
            "sudden_direction_change": self.sudden_direction_change,
            "angle_delta_deg": self.angle_delta_deg,
            "observation_count": self.observation_count,
        }


def _smallest_angle_diff_deg(angle_a: float, angle_b: float) -> float:
    """Return the smallest absolute angular difference in [0, 180] degrees."""
    diff = abs(angle_b - angle_a) % 360.0
    if diff > 180.0:
        diff = 360.0 - diff
    return round(diff, 2)


def _extract_history(track: TrackRecord | dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
    if isinstance(track, TrackRecord):
        track_id = track.track_id
        history = [
            {
                "frame_index": pt.frame_index,
                "timestamp": pt.timestamp,
                "bbox": pt.bbox,
                "center": pt.center,
            }
            for pt in track.history
        ]
        return track_id, history

    if isinstance(track, dict):
        track_id = int(track["track_id"])
        raw_history = track.get("history", [])
        if not isinstance(raw_history, list):
            raise TypeError("track['history'] must be a list")
        return track_id, raw_history

    raise TypeError("track must be a TrackRecord or a dictionary")


def _point_center(point: dict[str, Any]) -> tuple[float, float]:
    if "center" in point and point["center"] is not None:
        cx, cy = point["center"]
        return (float(cx), float(cy))
    if "bbox" in point and point["bbox"] is not None:
        return compute_center(point["bbox"])
    raise ValueError("History point must contain 'center' or 'bbox'")


class MovementAnalyzer:
    """Analyzes track history for pixel displacement, velocity, direction, and anomalies."""

    def __init__(self, config: TrajectoryConfig | None = None) -> None:
        self.config = config or TrajectoryConfig()

    def analyze_track(self, track: TrackRecord | dict[str, Any]) -> MovementSummary:
        """Compute movement metrics from a TrackRecord or compatible dict."""
        track_id, history = _extract_history(track)
        if not history:
            return MovementSummary(
                track_id=track_id,
                center=None,
                displacement_px=0.0,
                total_distance_px=0.0,
                velocity_px_per_sec=None,
                direction_deg=None,
                is_stationary=True,
                sudden_direction_change=False,
                angle_delta_deg=None,
                observation_count=0,
            )

        centers = [_point_center(pt) for pt in history]
        if len(centers) == 1:
            return MovementSummary(
                track_id=track_id,
                center=centers[0],
                displacement_px=0.0,
                total_distance_px=0.0,
                velocity_px_per_sec=None,
                direction_deg=None,
                is_stationary=True,
                sudden_direction_change=False,
                angle_delta_deg=None,
                observation_count=1,
            )

        total_distance = 0.0
        step_displacements: list[float] = []
        step_directions: list[float | None] = []
        for idx in range(1, len(centers)):
            disp, direction = calculate_displacement_and_direction(
                centers[idx - 1], centers[idx]
            )
            total_distance += disp
            step_displacements.append(disp)
            step_directions.append(direction)

        last_disp = step_displacements[-1]
        last_dir = step_directions[-1]

        prev_ts = float(history[-2].get("timestamp", math.nan))
        curr_ts = float(history[-1].get("timestamp", math.nan))
        velocity_px_per_sec: float | None = None
        if is_valid_timestamp_pair(prev_ts, curr_ts):
            velocity_px_per_sec = round(last_disp / (curr_ts - prev_ts), 2)

        is_stationary = last_disp < self.config.min_displacement_px

        sudden_direction_change = False
        angle_delta_deg: float | None = None
        if len(step_directions) >= 2:
            prev_disp = step_displacements[-2]
            prev_dir = step_directions[-2]
            if (
                prev_dir is not None
                and last_dir is not None
                and prev_disp >= self.config.min_step_displacement_px
                and last_disp >= self.config.min_step_displacement_px
            ):
                angle_delta_deg = _smallest_angle_diff_deg(prev_dir, last_dir)
                sudden_direction_change = (
                    angle_delta_deg >= self.config.direction_change_threshold_deg
                )

        return MovementSummary(
            track_id=track_id,
            center=centers[-1],
            displacement_px=last_disp,
            total_distance_px=round(total_distance, 2),
            velocity_px_per_sec=velocity_px_per_sec,
            direction_deg=last_dir,
            is_stationary=is_stationary,
            sudden_direction_change=sudden_direction_change,
            angle_delta_deg=angle_delta_deg,
            observation_count=len(centers),
        )

    def analyze_tracks(
        self, tracks: list[TrackRecord | dict[str, Any]]
    ) -> list[MovementSummary]:
        """Analyze a list of tracks and return MovementSummary for each."""
        return [self.analyze_track(track) for track in tracks]
