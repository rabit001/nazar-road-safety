from unittest.mock import MagicMock
import numpy as np
import pytest

from app.analytics import (
    ConflictAnalyzer,
    DatabaseUnavailableError,
    InMemoryRiskEventRepository,
    RiskConfig,
)
from app.pipeline import PipelineConfig, TrafficAnalyticsPipeline


def _det(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    class_id: int = 2,
    class_name: str = "car",
    confidence: float = 0.9,
) -> dict:
    return {
        "class_id": class_id,
        "class_name": class_name,
        "confidence": confidence,
        "bbox": [x1, y1, x2, y2],
    }


def test_empty_video_frame():
    pipeline = TrafficAnalyticsPipeline(repository=InMemoryRiskEventRepository())
    empty_frame = np.empty((0, 0, 3), dtype=np.uint8)
    result = pipeline.process_frame(empty_frame, frame_index=0, timestamp=0.0)

    assert result.detection_count == 0
    assert result.tracks == []
    assert result.risk_events == []
    assert result.processing_time_ms >= 0.0


def test_single_tracked_object():
    pipeline = TrafficAnalyticsPipeline(repository=InMemoryRiskEventRepository())
    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    r0 = pipeline.process_frame(frame, frame_index=0, timestamp=0.0, detections=[_det(10, 10, 50, 50)])
    r1 = pipeline.process_frame(frame, frame_index=1, timestamp=0.5, detections=[_det(20, 10, 60, 50)])

    assert len(r1.tracks) == 1
    assert len(r1.movement_summaries) == 1
    assert r1.movement_summaries[0].displacement_px > 0.0
    assert r1.risk_events == []


def test_two_approaching_objects_create_and_persist_event():
    repo = InMemoryRiskEventRepository()
    pipeline = TrafficAnalyticsPipeline(
        conflict_analyzer=ConflictAnalyzer(RiskConfig(proximity_threshold_px=90.0)),
        repository=repo,
    )
    frame = np.zeros((240, 320, 3), dtype=np.uint8)

    pipeline.process_frame(
        frame,
        frame_index=0,
        timestamp=0.0,
        detections=[_det(0, 0, 60, 60), _det(160, 0, 220, 60)],
    )
    r1 = pipeline.process_frame(
        frame,
        frame_index=1,
        timestamp=0.1,
        detections=[_det(15, 0, 75, 60), _det(145, 0, 205, 60)],
    )

    assert len(r1.risk_events) >= 1
    assert r1.risk_events[0].risk_level in ("medium", "high")
    assert len(r1.persisted_event_ids) >= 1
    assert repo.get_event(r1.persisted_event_ids[0]) is not None


def test_crossing_trajectories():
    repo = InMemoryRiskEventRepository()
    pipeline = TrafficAnalyticsPipeline(
        conflict_analyzer=ConflictAnalyzer(RiskConfig(cooldown_frames=0)),
        repository=repo,
    )
    frame = np.zeros((240, 320, 3), dtype=np.uint8)

    # Track A moves right along y=100; Track B moves down along x=100
    for idx in range(6):
        pipeline.process_frame(
            frame,
            frame_index=idx,
            timestamp=idx * 0.1,
            detections=[
                _det(20 + idx * 15, 70, 80 + idx * 15, 130),
                _det(70, 20 + idx * 15, 130, 80 + idx * 15),
            ],
        )

    all_events = repo.list_events()["items"]
    assert any(ev["measurements"].get("trajectories_intersect") for ev in all_events)


def test_repeated_event_suppression():
    repo = InMemoryRiskEventRepository()
    pipeline = TrafficAnalyticsPipeline(
        conflict_analyzer=ConflictAnalyzer(
            RiskConfig(proximity_threshold_px=90.0, cooldown_frames=5)
        ),
        repository=repo,
    )
    frame = np.zeros((240, 320, 3), dtype=np.uint8)

    pipeline.process_frame(frame, 0, 0.0, [_det(0, 0, 60, 60), _det(160, 0, 220, 60)])
    r1 = pipeline.process_frame(frame, 1, 0.1, [_det(15, 0, 75, 60), _det(145, 0, 205, 60)])
    r2 = pipeline.process_frame(frame, 2, 0.2, [_det(30, 0, 90, 60), _det(130, 0, 190, 60)])

    assert len(r1.risk_events) == 1
    assert len(r2.risk_events) == 0


def test_missing_timestamps_handled_safely():
    pipeline = TrafficAnalyticsPipeline(repository=InMemoryRiskEventRepository())
    frame = np.zeros((240, 320, 3), dtype=np.uint8)

    r0 = pipeline.process_frame(frame, frame_index=0, timestamp=None, detections=[_det(0, 0, 20, 20), _det(30, 0, 50, 20)])
    assert r0.timestamp is None
    assert len(r0.tracks) == 2


def test_repository_unavailable_handled_safely():
    failing_repo = MagicMock()
    failing_repo.save_event.side_effect = DatabaseUnavailableError("DB down")

    pipeline = TrafficAnalyticsPipeline(
        repository=failing_repo,
        config=PipelineConfig(fail_on_repository_error=False),
    )
    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    pipeline.process_frame(frame, 0, 0.0, [_det(0, 0, 20, 20), _det(140, 0, 160, 20)])
    r1 = pipeline.process_frame(frame, 1, 1.0, [_det(40, 0, 60, 20), _det(100, 0, 120, 20)])

    assert r1.persistence_error is not None
    assert r1.persisted_event_ids == []


def test_invalid_detection_input_raises():
    pipeline = TrafficAnalyticsPipeline()
    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    with pytest.raises(ValueError):
        pipeline.process_frame(
            frame,
            frame_index=0,
            timestamp=0.0,
            detections=[{"bbox": [10, 10, 5, 5], "confidence": 0.9, "class_id": 2}],
        )
