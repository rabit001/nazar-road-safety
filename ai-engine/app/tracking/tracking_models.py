from dataclasses import dataclass, field
from typing import Any

from app.detection.object_detector import TARGET_CLASSES


@dataclass(slots=True)
class TrackingConfig:
    """Configuration for ByteTrack object tracking, separate from detection."""

    track_high_thresh: float = 0.5
    track_low_thresh: float = 0.1
    new_track_thresh: float = 0.6
    track_buffer: int = 30
    match_thresh: float = 0.8
    fuse_score: bool = True
    frame_rate: int = 30
    max_history_length: int = 50
    max_missed_frames: int = 30
    target_classes: dict[int, str] = field(
        default_factory=lambda: dict(TARGET_CLASSES)
    )

    def __post_init__(self) -> None:
        for name in (
            "track_high_thresh",
            "track_low_thresh",
            "new_track_thresh",
            "match_thresh",
        ):
            value = getattr(self, name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be between 0.0 and 1.0")

        if self.track_buffer <= 0:
            raise ValueError("track_buffer must be greater than zero")
        if self.frame_rate <= 0:
            raise ValueError("frame_rate must be greater than zero")
        if self.max_history_length <= 0:
            raise ValueError("max_history_length must be greater than zero")
        if self.max_missed_frames < 0:
            raise ValueError("max_missed_frames must be non-negative")
        if not self.target_classes:
            raise ValueError("target_classes must not be empty")


@dataclass(slots=True)
class TrackPoint:
    """Single historical observation of a tracked object."""

    frame_index: int
    timestamp: float
    bbox: list[float]
    center: tuple[float, float]
    confidence: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "frame_index": self.frame_index,
            "timestamp": self.timestamp,
            "bbox": list(self.bbox),
            "center": list(self.center),
            "confidence": self.confidence,
        }


@dataclass(slots=True)
class TrackRecord:
    """Persistent state and history for a single tracked object."""

    track_id: int
    class_id: int
    class_name: str
    confidence: float
    bbox: list[float]
    center: tuple[float, float]
    state: str
    first_frame: int
    last_frame: int
    first_timestamp: float
    last_timestamp: float
    age: int = 1
    hits: int = 1
    missed_frames: int = 0
    history: list[TrackPoint] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "track_id": self.track_id,
            "class_id": self.class_id,
            "class_name": self.class_name,
            "confidence": self.confidence,
            "bbox": list(self.bbox),
            "center": list(self.center),
            "state": self.state,
            "first_frame": self.first_frame,
            "last_frame": self.last_frame,
            "first_timestamp": self.first_timestamp,
            "last_timestamp": self.last_timestamp,
            "age": self.age,
            "hits": self.hits,
            "missed_frames": self.missed_frames,
            "history": [point.to_dict() for point in self.history],
        }
