from collections.abc import Sequence
from typing import Any

from app.tracking.tracking_models import TrackPoint, TrackRecord


def compute_center(bbox: Sequence[float]) -> tuple[float, float]:
    """Return the (cx, cy) center point of an [x1, y1, x2, y2] bounding box."""
    if len(bbox) != 4:
        raise ValueError("bbox must contain exactly 4 coordinates")
    x1, y1, x2, y2 = (float(v) for v in bbox)
    return (round((x1 + x2) / 2.0, 2), round((y1 + y2) / 2.0, 2))


class TrackHistoryManager:
    """Manages persistent track state, position history, and track expiration."""

    def __init__(
        self,
        max_history_length: int = 50,
        max_missed_frames: int = 30,
    ) -> None:
        if max_history_length <= 0:
            raise ValueError("max_history_length must be greater than zero")
        if max_missed_frames < 0:
            raise ValueError("max_missed_frames must be non-negative")

        self.max_history_length = max_history_length
        self.max_missed_frames = max_missed_frames
        self._tracks: dict[int, TrackRecord] = {}

    def update(
        self,
        tracked_objects: list[dict[str, Any]],
        frame_index: int,
        timestamp: float | None = None,
    ) -> list[TrackRecord]:
        """Update track records for the current frame and expire stale tracks."""
        if frame_index < 0:
            raise ValueError("frame_index must be non-negative")

        resolved_ts = float(frame_index) if timestamp is None else float(timestamp)
        seen_ids: set[int] = set()

        for obj in tracked_objects:
            track_id = int(obj["track_id"])
            class_id = int(obj["class_id"])
            class_name = str(obj["class_name"])
            confidence = round(float(obj["confidence"]), 4)
            bbox = [round(float(v), 2) for v in obj["bbox"]]
            center = compute_center(bbox)
            seen_ids.add(track_id)

            point = TrackPoint(
                frame_index=frame_index,
                timestamp=resolved_ts,
                bbox=bbox,
                center=center,
                confidence=confidence,
            )

            existing = self._tracks.get(track_id)
            if existing is None:
                self._tracks[track_id] = TrackRecord(
                    track_id=track_id,
                    class_id=class_id,
                    class_name=class_name,
                    confidence=confidence,
                    bbox=bbox,
                    center=center,
                    state="new",
                    first_frame=frame_index,
                    last_frame=frame_index,
                    first_timestamp=resolved_ts,
                    last_timestamp=resolved_ts,
                    age=1,
                    hits=1,
                    missed_frames=0,
                    history=[point],
                )
            else:
                existing.class_id = class_id
                existing.class_name = class_name
                existing.confidence = confidence
                existing.bbox = bbox
                existing.center = center
                existing.state = "active"
                existing.last_frame = frame_index
                existing.last_timestamp = resolved_ts
                existing.age += 1
                existing.hits += 1
                existing.missed_frames = 0
                existing.history.append(point)
                if len(existing.history) > self.max_history_length:
                    existing.history = existing.history[-self.max_history_length :]

        expired_ids: list[int] = []
        for track_id, record in self._tracks.items():
            if track_id not in seen_ids:
                record.missed_frames += 1
                record.age += 1
                if record.missed_frames > self.max_missed_frames:
                    expired_ids.append(track_id)
                else:
                    record.state = "lost"

        for track_id in expired_ids:
            del self._tracks[track_id]

        return list(self._tracks.values())

    def get_track(self, track_id: int) -> TrackRecord | None:
        return self._tracks.get(track_id)

    def get_active_tracks(self) -> list[TrackRecord]:
        return [
            record
            for record in self._tracks.values()
            if record.state in ("new", "active")
        ]

    def get_all_tracks(self) -> list[TrackRecord]:
        return list(self._tracks.values())

    def clear(self) -> None:
        self._tracks.clear()
