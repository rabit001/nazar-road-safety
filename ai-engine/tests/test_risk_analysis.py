import math
import pytest

from app.analytics import (
    ConflictAnalyzer,
    ProximityAnalyzer,
    RiskConfig,
    TTCEstimator,
)
from app.tracking import TrackPoint, TrackRecord


def _make_track(
    track_id: int,
    observations: list[tuple[int, float, list[float]]],
) -> TrackRecord:
    history = [
        TrackPoint(
            frame_index=f_idx,
            timestamp=ts,
            bbox=bbox,
            center=((bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0),
            confidence=0.9,
        )
        for f_idx, ts, bbox in observations
    ]
    last = history[-1]
    return TrackRecord(
        track_id=track_id,
        class_id=2,
        class_name="car",
        confidence=0.9,
        bbox=last.bbox,
        center=last.center,
        state="active",
        first_frame=history[0].frame_index,
        last_frame=last.frame_index,
        first_timestamp=history[0].timestamp,
        last_timestamp=last.timestamp,
        age=len(history),
        hits=len(history),
        missed_frames=0,
        history=history,
    )


def test_two_objects_moving_toward_each_other():
    track_a = _make_track(1, [(0, 0.0, [0, 0, 20, 20]), (1, 1.0, [40, 0, 60, 20])])
    track_b = _make_track(2, [(0, 0.0, [140, 0, 160, 20]), (1, 1.0, [100, 0, 120, 20])])

    ttc = TTCEstimator().estimate(track_a, track_b)
    assert ttc.available is True
    assert ttc.ttc_seconds == pytest.approx(0.75, abs=0.01)
    assert ttc.closing_speed_px_per_sec == pytest.approx(80.0, abs=0.1)

    events = ConflictAnalyzer().analyze_frame([track_a, track_b], frame_index=1, timestamp=1.0)
    assert len(events) == 1
    assert events[0].risk_level == "high"
    assert events[0].evidence["reason"] == "approaching_with_short_ttc"


def test_two_objects_moving_apart():
    track_a = _make_track(1, [(0, 0.0, [40, 0, 60, 20]), (1, 1.0, [0, 0, 20, 20])])
    track_b = _make_track(2, [(0, 0.0, [60, 0, 80, 20]), (1, 1.0, [100, 0, 120, 20])])

    ttc = TTCEstimator().estimate(track_a, track_b)
    assert ttc.available is False
    assert ttc.ttc_seconds is None
    assert ttc.reason == "not_approaching_or_parallel"

    events = ConflictAnalyzer().analyze_frame([track_a, track_b], frame_index=1, timestamp=1.0)
    assert len(events) == 1
    assert events[0].risk_level == "low"


def test_parallel_movement():
    track_a = _make_track(1, [(0, 0.0, [0, 0, 20, 20]), (1, 1.0, [30, 0, 50, 20])])
    track_b = _make_track(2, [(0, 0.0, [0, 50, 20, 70]), (1, 1.0, [30, 50, 50, 70])])

    ttc = TTCEstimator().estimate(track_a, track_b)
    assert ttc.available is False
    assert ttc.reason == "not_approaching_or_parallel"

    events = ConflictAnalyzer().analyze_frame([track_a, track_b], frame_index=1, timestamp=1.0)
    assert len(events) == 1
    assert events[0].risk_level == "low"


def test_stationary_objects_proximity_not_near_miss():
    track_a = _make_track(1, [(0, 0.0, [0, 0, 20, 20]), (1, 1.0, [0, 0, 20, 20])])
    track_b = _make_track(2, [(0, 0.0, [30, 0, 50, 20]), (1, 1.0, [30, 0, 50, 20])])

    events = ConflictAnalyzer().analyze_frame([track_a, track_b], frame_index=1, timestamp=1.0)
    assert len(events) == 1
    assert events[0].risk_level == "low"
    assert events[0].evidence["reason"] == "close_proximity_without_approaching_motion"


def test_crossing_trajectories():
    track_a = _make_track(1, [(0, 0.0, [0, 40, 20, 60]), (1, 1.0, [80, 40, 100, 60])])
    track_b = _make_track(2, [(0, 0.0, [40, 0, 60, 20]), (1, 1.0, [40, 80, 60, 100])])

    events = ConflictAnalyzer().analyze_frame([track_a, track_b], frame_index=1, timestamp=1.0)
    assert len(events) == 1
    assert events[0].trajectories_intersect is True
    assert events[0].risk_level in ("medium", "high")


def test_insufficient_history_returns_unknown():
    track_a = _make_track(1, [(0, 0.0, [0, 0, 20, 20])])
    track_b = _make_track(2, [(0, 0.0, [30, 0, 50, 20])])

    ttc = TTCEstimator().estimate(track_a, track_b)
    assert ttc.available is False
    assert ttc.reason == "insufficient_history"

    events = ConflictAnalyzer().analyze_frame([track_a, track_b], frame_index=0, timestamp=0.0)
    assert len(events) == 1
    assert events[0].risk_level == "unknown"


def test_invalid_timestamps_return_unavailable():
    track_a = _make_track(1, [(0, 1.0, [0, 0, 20, 20]), (1, 1.0, [20, 0, 40, 20])])
    track_b = _make_track(2, [(0, 0.0, [60, 0, 80, 20]), (1, math.nan, [50, 0, 70, 20])])

    ttc = TTCEstimator().estimate(track_a, track_b)
    assert ttc.available is False
    assert ttc.reason == "invalid_timestamps"

    events = ConflictAnalyzer().analyze_frame([track_a, track_b], frame_index=1, timestamp=1.0)
    assert len(events) == 1
    assert events[0].risk_level == "unknown"


def test_duplicate_event_suppression_with_cooldown():
    track_a = _make_track(1, [(0, 0.0, [0, 0, 20, 20]), (1, 1.0, [40, 0, 60, 20])])
    track_b = _make_track(2, [(0, 0.0, [140, 0, 160, 20]), (1, 1.0, [100, 0, 120, 20])])

    analyzer = ConflictAnalyzer(RiskConfig(cooldown_frames=5))
    e1 = analyzer.analyze_frame([track_a, track_b], frame_index=1, timestamp=1.0)
    e2 = analyzer.analyze_frame([track_a, track_b], frame_index=2, timestamp=1.03)
    e3 = analyzer.analyze_frame([track_a, track_b], frame_index=6, timestamp=1.16)

    assert len(e1) == 1
    assert len(e2) == 0
    assert len(e3) == 1


def test_missing_tracking_ids_raise_explicitly():
    analyzer = ProximityAnalyzer()
    with pytest.raises(ValueError, match="track_id"):
        analyzer.measure_pair({"bbox": [0, 0, 10, 10]}, {"track_id": 2, "bbox": [20, 0, 30, 10]})
