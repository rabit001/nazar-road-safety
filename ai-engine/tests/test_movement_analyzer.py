import math
import pytest

from app.tracking import (
    MovementAnalyzer,
    TrackPoint,
    TrackRecord,
    TrajectoryConfig,
    TrajectoryEstimator,
)


def _make_track(
    track_id: int,
    points: list[tuple[int, float, list[float]]],
) -> TrackRecord:
    history = [
        TrackPoint(
            frame_index=frame_idx,
            timestamp=ts,
            bbox=bbox,
            center=((bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0),
            confidence=0.9,
        )
        for frame_idx, ts, bbox in points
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


def test_trajectory_estimator_maintains_history_and_velocity():
    estimator = TrajectoryEstimator(TrajectoryConfig(max_points=3))
    estimator.update(1, [0, 0, 20, 20], frame_index=0, timestamp=0.0)
    estimator.update(1, [30, 0, 50, 20], frame_index=1, timestamp=1.0)
    estimator.update(1, [60, 0, 80, 20], frame_index=2, timestamp=2.0)
    traj = estimator.update(1, [90, 0, 110, 20], frame_index=3, timestamp=3.0)

    assert len(traj.points) == 3
    assert traj.points[0].frame_index == 1
    assert traj.points[-1].center == (100.0, 10.0)
    assert traj.points[-1].displacement_px == 30.0
    assert traj.points[-1].velocity_px_per_sec == 30.0
    assert traj.points[-1].direction_deg == 0.0
    assert traj.total_distance_px == 90.0


def test_movement_analyzer_displacement_velocity_and_direction():
    track = _make_track(
        1,
        [
            (0, 0.0, [0, 0, 20, 20]),      # center (10, 10)
            (1, 0.5, [0, 40, 20, 60]),     # center (10, 50) -> +40px in y
        ],
    )
    analyzer = MovementAnalyzer()
    summary = analyzer.analyze_track(track)

    assert summary.track_id == 1
    assert summary.center == (10.0, 50.0)
    assert summary.displacement_px == 40.0
    assert summary.total_distance_px == 40.0
    assert summary.velocity_px_per_sec == 80.0
    assert summary.direction_deg == 90.0
    assert summary.is_stationary is False
    assert summary.sudden_direction_change is False


def test_stationary_object_detection():
    track = _make_track(
        2,
        [
            (0, 0.0, [100, 100, 140, 140]),
            (1, 1.0, [101, 100, 141, 140]),  # 1.0 px < min_displacement_px (2.0)
        ],
    )
    analyzer = MovementAnalyzer(TrajectoryConfig(min_displacement_px=2.0))
    summary = analyzer.analyze_track(track)

    assert summary.is_stationary is True
    assert summary.displacement_px == 1.0


def test_sudden_direction_change_detection():
    track = _make_track(
        3,
        [
            (0, 0.0, [0, 0, 20, 20]),     # (10, 10)
            (1, 1.0, [50, 0, 70, 20]),    # (60, 10) -> 0 deg
            (2, 2.0, [50, 50, 70, 70]),   # (60, 60) -> 90 deg
        ],
    )
    analyzer = MovementAnalyzer(TrajectoryConfig(direction_change_threshold_deg=60.0))
    summary = analyzer.analyze_track(track)

    assert summary.sudden_direction_change is True
    assert summary.angle_delta_deg == 90.0


def test_missing_observations_and_single_point():
    analyzer = MovementAnalyzer()

    empty_summary = analyzer.analyze_track({"track_id": 10, "history": []})
    assert empty_summary.center is None
    assert empty_summary.velocity_px_per_sec is None
    assert empty_summary.is_stationary is True
    assert empty_summary.observation_count == 0

    single_summary = analyzer.analyze_track(
        {"track_id": 11, "history": [{"frame_index": 0, "timestamp": 0.0, "bbox": [0, 0, 10, 10]}]}
    )
    assert single_summary.center == (5.0, 5.0)
    assert single_summary.velocity_px_per_sec is None
    assert single_summary.is_stationary is True
    assert single_summary.observation_count == 1


def test_irregular_or_invalid_timestamps_skip_velocity():
    track_same_ts = _make_track(
        4,
        [
            (0, 1.0, [0, 0, 20, 20]),
            (1, 1.0, [20, 0, 40, 20]),
        ],
    )
    track_decreasing_ts = _make_track(
        5,
        [
            (0, 2.0, [0, 0, 20, 20]),
            (1, 1.0, [20, 0, 40, 20]),
        ],
    )
    track_nan_ts = _make_track(
        6,
        [
            (0, 0.0, [0, 0, 20, 20]),
            (1, math.nan, [20, 0, 40, 20]),
        ],
    )

    analyzer = MovementAnalyzer()
    for track in (track_same_ts, track_decreasing_ts, track_nan_ts):
        summary = analyzer.analyze_track(track)
        assert summary.displacement_px == 20.0
        assert summary.velocity_px_per_sec is None


def test_invalid_config_and_inputs():
    with pytest.raises(ValueError):
        TrajectoryConfig(max_points=0)
    with pytest.raises(ValueError):
        TrajectoryConfig(direction_change_threshold_deg=0.0)
    with pytest.raises(TypeError):
        MovementAnalyzer().analyze_track("invalid")  # type: ignore[arg-type]
