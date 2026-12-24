import time
from typing import Any

import numpy as np

from app.analytics.conflict_analyzer import ConflictAnalyzer
from app.analytics.event_manager import RiskEventManager
from app.analytics.event_repository import (
    DatabaseUnavailableError,
    RiskEventRepository,
)
from app.pipeline.pipeline_models import PipelineConfig, PipelineResult
from app.detection.combined_detector import COMBINED_CLASSES
from app.detection.vehicle_detector import VEHICLE_CLASSES
from app.tracking.bytetrack_tracker import ByteTrackTracker
from app.tracking.tracking_models import TrackingConfig
from app.tracking.movement_analyzer import MovementAnalyzer


class TrafficAnalyticsPipeline:
    """Modular end-to-end pipeline connecting detection, tracking, analytics, and storage."""

    def __init__(
        self,
        detector: Any | None = None,
        tracker: ByteTrackTracker | None = None,
        movement_analyzer: MovementAnalyzer | None = None,
        conflict_analyzer: ConflictAnalyzer | None = None,
        event_manager: RiskEventManager | None = None,
        repository: RiskEventRepository | None = None,
        config: PipelineConfig | None = None,
    ) -> None:
        self.detector = detector
        if tracker is not None:
            self.tracker = tracker
        elif type(detector).__name__ == "CombinedDetector":
            self.tracker = ByteTrackTracker(config=TrackingConfig(target_classes=COMBINED_CLASSES))
        elif type(detector).__name__ == "VehicleDetector":
            self.tracker = ByteTrackTracker(config=TrackingConfig(target_classes=VEHICLE_CLASSES))
        else:
            self.tracker = ByteTrackTracker()
        self.movement_analyzer = movement_analyzer or MovementAnalyzer()
        self.conflict_analyzer = conflict_analyzer or ConflictAnalyzer()
        self.event_manager = event_manager or RiskEventManager()
        self.repository = repository
        self._pending_persist_ids: list[str] = []
        self.config = config or PipelineConfig()

    def _obtain_detections(
        self,
        frame: np.ndarray | None,
        detections: list[dict[str, Any]] | None,
    ) -> list[dict[str, Any]]:
        if detections is not None:
            return detections
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            return []
        if self.detector is None:
            return []
        if hasattr(self.detector, "detect"):
            return self.detector.detect(frame)
        if callable(self.detector):
            return self.detector(frame)
        raise TypeError("detector must be callable or expose a .detect(frame) method")

    def process_frame(
        self,
        frame: np.ndarray | None,
        frame_index: int,
        timestamp: float | None = None,
        detections: list[dict[str, Any]] | None = None,
        frame_path: str | None = None,
    ) -> PipelineResult:
        """Process a single video frame through tracking, analytics, and persistence."""
        if frame_index < 0:
            raise ValueError("frame_index must be non-negative")

        start_time = time.perf_counter()
        resolved_detections = self._obtain_detections(frame, detections)

        tracks = self.tracker.update(
            detections=resolved_detections,
            frame_index=frame_index,
            timestamp=timestamp,
            frame=frame,
        )
        movement_summaries = self.movement_analyzer.analyze_tracks(tracks)
        risk_events = self.conflict_analyzer.analyze_frame(
            tracks=tracks,
            frame_index=frame_index,
            timestamp=timestamp,
        )

        class_map = {t.track_id: t.class_name for t in tracks}
        managed_events = self.event_manager.ingest(
            risk_events=risk_events,
            frame_index=frame_index,
            timestamp=timestamp,
            class_map=class_map,
            frame_path=frame_path,
        )

        persisted_ids: list[str] = []
        persistence_error: str | None = None
        if self.repository is not None and self.config.persist_events:
            for dirty_ev in self.event_manager.get_last_dirty_events():
                if dirty_ev.event_id not in self._pending_persist_ids:
                    self._pending_persist_ids.append(dirty_ev.event_id)
            still_pending: list[str] = []
            for idx, eid in enumerate(self._pending_persist_ids):
                managed = self.event_manager.get_event(eid)
                if managed is None:
                    continue
                try:
                    self.repository.save_event(managed)
                    persisted_ids.append(managed.event_id)
                except DatabaseUnavailableError as exc:
                    if self.config.fail_on_repository_error:
                        raise
                    persistence_error = str(exc)
                    still_pending.extend(self._pending_persist_ids[idx:])
                    break
            self._pending_persist_ids = still_pending

        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 3)
        return PipelineResult(
            frame_index=frame_index,
            timestamp=timestamp,
            detection_count=len(resolved_detections),
            tracks=tracks,
            movement_summaries=movement_summaries,
            risk_events=risk_events,
            managed_events=managed_events,
            persisted_event_ids=persisted_ids,
            persistence_error=persistence_error,
            processing_time_ms=elapsed_ms,
        )

    def reset(self) -> None:
        self.tracker.reset()
        self.conflict_analyzer.reset()
        self.event_manager.clear()
