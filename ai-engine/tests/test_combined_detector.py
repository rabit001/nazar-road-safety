from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from app.detection import (
    COMBINED_CLASSES,
    PEDESTRIAN_CLASS_ID,
    CombinedDetector,
    CombinedDetectorConfig,
)
from app.pipeline import TrafficAnalyticsPipeline
from app.tracking import ByteTrackTracker, TrackingConfig


class _FakeTensor:
    def __init__(self, data):
        self._data = data

    def __getitem__(self, idx):
        return _FakeTensor(self._data[idx]) if isinstance(self._data[idx], list) else self._data[idx]

    def tolist(self):
        return list(self._data)


def _fake_result(boxes):
    return SimpleNamespace(
        boxes=[
            SimpleNamespace(
                cls=_FakeTensor([b["class_id"]]),
                conf=_FakeTensor([b["confidence"]]),
                xyxy=_FakeTensor([b["bbox"]]),
            )
            for b in boxes
        ]
    )


def test_combined_classes_no_collision():
    assert len(COMBINED_CLASSES) == 8
    assert COMBINED_CLASSES[0] == "car"
    assert COMBINED_CLASSES[6] == "other_vehicle"
    assert COMBINED_CLASSES[PEDESTRIAN_CLASS_ID] == "pedestrian"


def test_missing_and_invalid_checkpoints(tmp_path, monkeypatch):
    monkeypatch.delenv("NAZAR_VEHICLE_MODEL_PATH", raising=False)
    monkeypatch.delenv("NAZAR_PEDESTRIAN_MODEL_PATH", raising=False)

    with pytest.raises(ValueError, match="Vehicle model path"):
        CombinedDetector(CombinedDetectorConfig())

    veh = tmp_path / "veh.pt"
    veh.write_bytes(b"v")
    with patch("app.detection.vehicle_detector.YOLO"):
        with pytest.raises(ValueError, match="Pedestrian model path"):
            CombinedDetector(CombinedDetectorConfig(vehicle_model_path=str(veh)))

        with pytest.raises(FileNotFoundError):
            CombinedDetector(
                CombinedDetectorConfig(
                    vehicle_model_path=str(veh),
                    pedestrian_model_path=str(tmp_path / "missing_ped.pt"),
                )
            )


def test_combined_detector_mixed_empty_and_pipeline_compat(tmp_path):
    veh = tmp_path / "veh.pt"
    ped = tmp_path / "ped.pt"
    veh.write_bytes(b"v")
    ped.write_bytes(b"p")

    veh_model = MagicMock()
    ped_model = MagicMock()

    veh_model.predict.return_value = [
        _fake_result([{"class_id": 0, "confidence": 0.90, "bbox": [10.0, 10.0, 60.0, 60.0]}])
    ]
    ped_model.predict.return_value = [
        _fake_result([
            {"class_id": 0, "confidence": 0.20, "bbox": [100.0, 20.0, 125.0, 80.0]},
            {"class_id": 0, "confidence": 0.10, "bbox": [150.0, 20.0, 175.0, 80.0]},
        ])
    ]

    with (
        patch("app.detection.vehicle_detector.YOLO", return_value=veh_model),
        patch("app.detection.combined_detector.YOLO", return_value=ped_model),
    ):
        detector = CombinedDetector(
            CombinedDetectorConfig(
                vehicle_model_path=str(veh),
                pedestrian_model_path=str(ped),
            )
        )
        detections = detector.detect(np.zeros((240, 320, 3), dtype=np.uint8))

    assert len(detections) == 2
    assert detections[0]["class_id"] == 0
    assert detections[0]["class_name"] == "car"
    assert detections[1]["class_id"] == 7
    assert detections[1]["class_name"] == "pedestrian"

    # Empty predictions
    veh_model.predict.return_value = [_fake_result([])]
    ped_model.predict.return_value = [_fake_result([])]
    assert detector.detect(np.zeros((240, 320, 3), dtype=np.uint8)) == []

    # Pipeline compatibility with COMBINED_CLASSES
    veh_model.predict.return_value = [
        _fake_result([{"class_id": 0, "confidence": 0.90, "bbox": [10.0, 10.0, 60.0, 60.0]}])
    ]
    ped_model.predict.return_value = [
        _fake_result([{"class_id": 0, "confidence": 0.22, "bbox": [100.0, 20.0, 125.0, 80.0]}])
    ]
    tracker = ByteTrackTracker(
        TrackingConfig(
            target_classes=COMBINED_CLASSES,
            track_high_thresh=0.15,
            new_track_thresh=0.15,
        )
    )
    pipeline = TrafficAnalyticsPipeline(detector=detector, tracker=tracker)
    res = pipeline.process_frame(np.zeros((240, 320, 3), dtype=np.uint8), frame_index=0, timestamp=0.0)
    assert res.detection_count == 2
    assert {t.class_name for t in res.tracks} == {"car", "pedestrian"}
