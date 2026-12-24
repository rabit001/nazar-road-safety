from types import SimpleNamespace
from typing import Any

import numpy as np
from ultralytics.trackers.byte_tracker import BYTETracker

from app.tracking.track_history import TrackHistoryManager
from app.tracking.tracking_models import TrackRecord, TrackingConfig


class _DetectionResultsAdapter:
    """Adapter exposing NAZAR detection dicts in Ultralytics BYTETracker format."""

    def __init__(
        self,
        xyxy: np.ndarray,
        conf: np.ndarray,
        cls: np.ndarray,
    ) -> None:
        self.xyxy = xyxy
        self.conf = conf
        self.cls = cls

        if len(xyxy) == 0:
            self.xywh = np.empty((0, 4), dtype=np.float32)
        else:
            widths = xyxy[:, 2] - xyxy[:, 0]
            heights = xyxy[:, 3] - xyxy[:, 1]
            cx = xyxy[:, 0] + widths / 2.0
            cy = xyxy[:, 1] + heights / 2.0
            self.xywh = np.stack([cx, cy, widths, heights], axis=1).astype(np.float32)

    @classmethod
    def from_detections(cls, detections: list[dict[str, Any]]) -> "_DetectionResultsAdapter":
        if not detections:
            return cls(
                xyxy=np.empty((0, 4), dtype=np.float32),
                conf=np.empty((0,), dtype=np.float32),
                cls=np.empty((0,), dtype=np.float32),
            )

        xyxy = np.array([d["bbox"] for d in detections], dtype=np.float32)
        conf = np.array([d["confidence"] for d in detections], dtype=np.float32)
        cls_ids = np.array([d["class_id"] for d in detections], dtype=np.float32)
        return cls(xyxy=xyxy, conf=conf, cls=cls_ids)

    def __len__(self) -> int:
        return len(self.conf)

    def __getitem__(self, mask: Any) -> "_DetectionResultsAdapter":
        return _DetectionResultsAdapter(
            xyxy=self.xyxy[mask],
            conf=self.conf[mask],
            cls=self.cls[mask],
        )


class ByteTrackTracker:
    """Object tracker integrating Ultralytics BYTETracker with NAZAR detections."""

    def __init__(self, config: TrackingConfig | None = None) -> None:
        self.config = config or TrackingConfig()
        self._tracker = self._create_byte_tracker(self.config)
        self.history = TrackHistoryManager(
            max_history_length=self.config.max_history_length,
            max_missed_frames=self.config.max_missed_frames,
        )

    @staticmethod
    def _create_byte_tracker(config: TrackingConfig) -> BYTETracker:
        args = SimpleNamespace(
            track_high_thresh=config.track_high_thresh,
            track_low_thresh=config.track_low_thresh,
            new_track_thresh=config.new_track_thresh,
            track_buffer=config.track_buffer,
            match_thresh=config.match_thresh,
            fuse_score=config.fuse_score,
        )
        return BYTETracker(args)

    def _validate_and_filter_detections(
        self, detections: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        if not isinstance(detections, list):
            raise TypeError("detections must be a list of detection dictionaries")

        filtered: list[dict[str, Any]] = []
        for det in detections:
            if not isinstance(det, dict):
                raise TypeError("Each detection must be a dictionary")
            if "bbox" not in det or "confidence" not in det or "class_id" not in det:
                raise ValueError(
                    "Each detection must contain 'bbox', 'confidence', and 'class_id'"
                )
            bbox = det["bbox"]
            if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
                raise ValueError("Detection 'bbox' must be a 4-element sequence")

            x1, y1, x2, y2 = (float(v) for v in bbox)
            if x2 <= x1 or y2 <= y1:
                raise ValueError("Detection 'bbox' must have x2 > x1 and y2 > y1")

            conf = float(det["confidence"])
            if not 0.0 <= conf <= 1.0:
                raise ValueError("Detection 'confidence' must be between 0.0 and 1.0")

            class_id = int(det["class_id"])
            if class_id not in self.config.target_classes:
                continue

            filtered.append(
                {
                    "class_id": class_id,
                    "class_name": det.get(
                        "class_name", self.config.target_classes[class_id]
                    ),
                    "confidence": conf,
                    "bbox": [x1, y1, x2, y2],
                }
            )
        return filtered

    def update(
        self,
        detections: list[dict[str, Any]],
        frame_index: int,
        timestamp: float | None = None,
        frame: np.ndarray | None = None,
    ) -> list[TrackRecord]:
        """Update tracker state with detections from a single frame."""
        if frame_index < 0:
            raise ValueError("frame_index must be non-negative")

        filtered = self._validate_and_filter_detections(detections)
        class_name_by_id = {d["class_id"]: d["class_name"] for d in filtered}
        adapter = _DetectionResultsAdapter.from_detections(filtered)
        raw_tracks = self._tracker.update(adapter, img=frame)

        tracked_objects: list[dict[str, Any]] = []
        for row in raw_tracks:
            # BYTETracker.update returns [x1, y1, x2, y2, track_id, score, cls, idx]
            x1, y1, x2, y2, track_id, score, cls_id = row[:7]
            cid = int(cls_id)
            tracked_objects.append(
                {
                    "track_id": int(track_id),
                    "class_id": cid,
                    "class_name": class_name_by_id.get(
                        cid, self.config.target_classes.get(cid, str(cid))
                    ),
                    "confidence": float(score),
                    "bbox": [float(x1), float(y1), float(x2), float(y2)],
                }
            )

        return self.history.update(
            tracked_objects=tracked_objects,
            frame_index=frame_index,
            timestamp=timestamp,
        )

    def reset(self) -> None:
        """Reset tracker and clear all stored track history."""
        self._tracker = self._create_byte_tracker(self.config)
        self.history.clear()
