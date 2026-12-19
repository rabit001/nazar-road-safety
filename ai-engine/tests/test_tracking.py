import cv2
import numpy as np
import pytest

from app.tracking import (
    ByteTrackTracker,
    TrackHistoryManager,
    TrackingConfig,
    compute_center,
)
from app.tracking.visualizer import draw_tracks, draw_tracks_on_image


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


def test_new_track_creation_and_center_calculation():
    tracker = ByteTrackTracker()
    tracks = tracker.update([_det(100, 100, 200, 200)], frame_index=0, timestamp=0.0)

    assert len(tracks) == 1
    track = tracks[0]
    assert track.track_id >= 1
    assert track.class_id == 2
    assert track.class_name == "car"
    assert track.state == "new"
    assert track.center == (150.0, 150.0)
    assert track.age == 1
    assert track.hits == 1
    assert track.missed_frames == 0
    assert len(track.history) == 1


def test_same_object_id_consistency_across_frames():
    tracker = ByteTrackTracker()
    t0 = tracker.update([_det(100, 100, 200, 200)], frame_index=0, timestamp=0.0)
    first_id = t0[0].track_id

    t1 = tracker.update([_det(105, 102, 205, 202)], frame_index=1, timestamp=0.033)
    assert len(t1) == 1
    assert t1[0].track_id == first_id
    assert t1[0].state == "active"
    assert t1[0].hits == 2
    assert len(t1[0].history) == 2


def test_multiple_simultaneous_objects_and_class_consistency():
    tracker = ByteTrackTracker()
    frame0 = [
        _det(50, 50, 150, 150, class_id=2, class_name="car", confidence=0.92),
        _det(300, 200, 420, 340, class_id=7, class_name="truck", confidence=0.88),
    ]
    t0 = tracker.update(frame0, frame_index=0)
    assert len(t0) == 2
    ids_by_class = {t.class_name: t.track_id for t in t0}
    assert ids_by_class["car"] != ids_by_class["truck"]

    frame1 = [
        _det(55, 52, 155, 152, class_id=2, class_name="car", confidence=0.91),
        _det(304, 203, 424, 343, class_id=7, class_name="truck", confidence=0.87),
    ]
    t1 = tracker.update(frame1, frame_index=1)
    assert len(t1) == 2
    ids_by_class_1 = {t.class_name: t.track_id for t in t1}
    assert ids_by_class_1 == ids_by_class


def test_missing_detection_keeps_track_as_lost_before_expiration():
    config = TrackingConfig(max_missed_frames=3, track_buffer=5)
    tracker = ByteTrackTracker(config=config)

    t0 = tracker.update([_det(100, 100, 200, 200)], frame_index=0)
    track_id = t0[0].track_id

    t1 = tracker.update([], frame_index=1)
    assert len(t1) == 1
    assert t1[0].track_id == track_id
    assert t1[0].state == "lost"
    assert t1[0].missed_frames == 1
    assert len(t1[0].history) == 1


def test_track_expiration_after_max_missed_frames():
    config = TrackingConfig(max_missed_frames=2, track_buffer=5)
    tracker = ByteTrackTracker(config=config)

    tracker.update([_det(100, 100, 200, 200)], frame_index=0)
    tracker.update([], frame_index=1)
    tracker.update([], frame_index=2)
    t3 = tracker.update([], frame_index=3)

    assert t3 == []
    assert tracker.history.get_all_tracks() == []


def test_history_limits():
    manager = TrackHistoryManager(max_history_length=3, max_missed_frames=5)
    for idx in range(6):
        manager.update(
            [
                {
                    "track_id": 1,
                    "class_id": 2,
                    "class_name": "car",
                    "confidence": 0.9,
                    "bbox": [10 + idx, 10, 50 + idx, 50],
                }
            ],
            frame_index=idx,
        )

    track = manager.get_track(1)
    assert track is not None
    assert len(track.history) == 3
    assert [p.frame_index for p in track.history] == [3, 4, 5]


def test_empty_frames_and_reset():
    tracker = ByteTrackTracker()
    assert tracker.update([], frame_index=0) == []
    tracker.update([_det(100, 100, 200, 200)], frame_index=1)
    tracker.update([_det(102, 101, 202, 201)], frame_index=2)
    assert len(tracker.history.get_all_tracks()) == 1
    tracker.reset()
    assert tracker.history.get_all_tracks() == []


def test_invalid_input_handling():
    with pytest.raises(ValueError):
        TrackingConfig(track_high_thresh=1.5)
    with pytest.raises(ValueError):
        TrackingConfig(max_history_length=0)
    with pytest.raises(ValueError):
        compute_center([1, 2, 3])

    tracker = ByteTrackTracker()
    with pytest.raises(ValueError):
        tracker.update([], frame_index=-1)
    with pytest.raises(TypeError):
        tracker.update("not-a-list", frame_index=0)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        tracker.update([{"bbox": [10, 10, 5, 5], "confidence": 0.9, "class_id": 2}], frame_index=0)
    with pytest.raises(ValueError):
        tracker.update([{"bbox": [10, 10, 20, 20], "confidence": 1.2, "class_id": 2}], frame_index=0)


def test_tracking_visualizer_draws_boxes_and_trails(tmp_path):
    tracker = ByteTrackTracker()
    tracker.update([_det(40, 40, 120, 120)], frame_index=0)
    tracks = tracker.update([_det(50, 45, 130, 125)], frame_index=1)

    image = np.zeros((240, 320, 3), dtype=np.uint8)
    annotated = draw_tracks_on_image(image, tracks, show_trails=True)
    assert annotated.shape == image.shape
    assert np.any(annotated != 0)

    input_path = tmp_path / "frame.jpg"
    output_path = tmp_path / "out" / "tracked.jpg"
    assert cv2.imwrite(str(input_path), image)

    saved = draw_tracks(str(input_path), tracks, str(output_path), show_trails=False)
    assert saved == str(output_path)
    assert output_path.exists()
