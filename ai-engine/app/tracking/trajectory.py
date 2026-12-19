from dataclasses import dataclass, field
import math
from typing import Any

from app.tracking.track_history import compute_center


@dataclass(slots=True)
class TrajectoryConfig:
    """Configuration for trajectory estimation and movement thresholds."""

    max_points: int = 50
    min_displacement_px: float = 2.0
    direction_change_threshold_deg: float = 60.0
    min_step_displacement_px: float = 1.0

    def __post_init__(self) -> None:
        if self.max_points <= 0:
            raise ValueError("max_points must be greater than zero")
        if self.min_displacement_px < 0:
            raise ValueError("min_displacement_px must be non-negative")
        if not 0.0 < self.direction_change_threshold_deg <= 180.0:
            raise ValueError(
                "direction_change_threshold_deg must be in (0.0, 180.0]"
            )
        if self.min_step_displacement_px < 0:
            raise ValueError("min_step_displacement_px must be non-negative")


@dataclass(slots=True)
class TrajectoryPoint:
    """Single point along an object's estimated trajectory."""

    frame_index: int
    timestamp: float
    center: tuple[float, float]
    displacement_px: float = 0.0
    velocity_px_per_sec: float | None = None
    direction_deg: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "frame_index": self.frame_index,
            "timestamp": self.timestamp,
            "center": list(self.center),
            "displacement_px": self.displacement_px,
            "velocity_px_per_sec": self.velocity_px_per_sec,
            "direction_deg": self.direction_deg,
        }


@dataclass(slots=True)
class Trajectory:
    """Maintained trajectory history for a single tracked object."""

    track_id: int
    points: list[TrajectoryPoint] = field(default_factory=list)
    total_distance_px: float = 0.0

    @property
    def net_displacement_px(self) -> float:
        if len(self.points) < 2:
            return 0.0
        start = self.points[0].center
        end = self.points[-1].center
        return round(math.hypot(end[0] - start[0], end[1] - start[1]), 2)


def is_valid_timestamp_pair(prev_ts: float, curr_ts: float) -> bool:
    """Return True if both timestamps are finite and strictly increasing."""
    return (
        math.isfinite(prev_ts)
        and math.isfinite(curr_ts)
        and curr_ts > prev_ts
    )


def calculate_displacement_and_direction(
    prev_center: tuple[float, float],
    curr_center: tuple[float, float],
) -> tuple[float, float | None]:
    """Return (pixel_displacement, direction_deg) between two centers."""
    dx = curr_center[0] - prev_center[0]
    dy = curr_center[1] - prev_center[1]
    displacement = math.hypot(dx, dy)
    if displacement == 0.0:
        return 0.0, None
    angle = math.degrees(math.atan2(dy, dx))
    return round(displacement, 2), round(angle, 2)


class TrajectoryEstimator:
    """Maintains per-track trajectory history from bounding-box observations."""

    def __init__(self, config: TrajectoryConfig | None = None) -> None:
        self.config = config or TrajectoryConfig()
        self._trajectories: dict[int, Trajectory] = {}

    def update(
        self,
        track_id: int,
        bbox: list[float] | tuple[float, float, float, float],
        frame_index: int,
        timestamp: float,
    ) -> Trajectory:
        """Append a new observation for track_id and return its updated Trajectory."""
        if frame_index < 0:
            raise ValueError("frame_index must be non-negative")

        center = compute_center(bbox)
        trajectory = self._trajectories.get(track_id)
        if trajectory is None:
            trajectory = Trajectory(track_id=track_id)
            self._trajectories[track_id] = trajectory

        displacement_px = 0.0
        velocity_px_per_sec: float | None = None
        direction_deg: float | None = None

        if trajectory.points:
            prev = trajectory.points[-1]
            displacement_px, direction_deg = calculate_displacement_and_direction(
                prev.center, center
            )
            trajectory.total_distance_px = round(
                trajectory.total_distance_px + displacement_px, 2
            )
            if is_valid_timestamp_pair(prev.timestamp, float(timestamp)):
                dt = float(timestamp) - prev.timestamp
                velocity_px_per_sec = round(displacement_px / dt, 2)

        point = TrajectoryPoint(
            frame_index=frame_index,
            timestamp=float(timestamp),
            center=center,
            displacement_px=displacement_px,
            velocity_px_per_sec=velocity_px_per_sec,
            direction_deg=direction_deg,
        )
        trajectory.points.append(point)
        if len(trajectory.points) > self.config.max_points:
            trajectory.points = trajectory.points[-self.config.max_points :]

        return trajectory

    def get_trajectory(self, track_id: int) -> Trajectory | None:
        return self._trajectories.get(track_id)

    def remove_trajectory(self, track_id: int) -> None:
        self._trajectories.pop(track_id, None)

    def clear(self) -> None:
        self._trajectories.clear()
