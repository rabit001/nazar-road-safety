from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from app.detection import (
    TARGET_CLASSES,
    VEHICLE_CLASSES,
    VehicleDetector,
    VehicleDetectorConfig,
    create_detector,
)
from app.pipeline import TrafficAnalyticsPipeline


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


def test_vehicle_classes_and_coco_preserved():
    assert TARGET_CLASSES[0] == "person"
    assert len(VEHICLE_CLASSES) == 7
    assert "person" not in VEHICLE_CLASSES.values()
    assert VEHICLE_CLASSES[3] == "three_wheeler"
    assert VEHICLE_CLASSES[4] == "two_wheeler"


def test_invalid_model_paths_and_config_raise(tmp_path, monkeypatch):
    monkeypatch.delenv("NAZAR_VEHICLE_MODEL_PATH", raising=False)
    with pytest.raises(ValueError, match="not configured"):
        VehicleDetectorConfig().resolve_model_path()

    missing = tmp_path / "missing.pt"
    with pytest.raises(FileNotFoundError):
        VehicleDetector(VehicleDetectorConfig(model_path=str(missing)))

    with pytest.raises(ValueError):
        VehicleDetectorConfig(confidence=1.5)


def test_create_detector_selection(tmp_path):
    ckpt = tmp_path / "best.pt"
    ckpt.write_bytes(b"fake")

    with patch("app.detection.object_detector.YOLO") as mock_coco_yolo:
        coco = create_detector("coco")
        mock_coco_yolo.assert_called_once()
        assert coco is not None

    with patch("app.detection.vehicle_detector.YOLO") as mock_veh_yolo:
        veh = create_detector("vehicle", model_path=str(ckpt))
        mock_veh_yolo.assert_called_once_with(str(ckpt))
        assert isinstance(veh, VehicleDetector)

    with pytest.raises(ValueError, match="Unsupported detector_type"):
        create_detector("unknown")


def test_vehicle_detector_class_mapping_confidence_and_pipeline_compat(tmp_path):
    ckpt = tmp_path / "best.pt"
    ckpt.write_bytes(b"fake")

    fake_model = MagicMock()
    fake_model.predict.return_value = [
        _fake_result(
            [
                {"class_id": 0, "confidence": 0.91, "bbox": [10.0, 20.0, 80.0, 90.0]},
                {"class_id": 3, "confidence": 0.85, "bbox": [100.0, 20.0, 170.0, 90.0]},
                {"class_id": 4, "confidence": 0.10, "bbox": [200.0, 20.0, 250.0, 90.0]},
                {"class_id": 99, "confidence": 0.99, "bbox": [1.0, 1.0, 5.0, 5.0]},
            ]
        )
    ]

    with patch("app.detection.vehicle_detector.YOLO", return_value=fake_model):
        detector = VehicleDetector(VehicleDetectorConfig(model_path=str(ckpt), confidence=0.25))
        detections = detector.detect(np.zeros((240, 320, 3), dtype=np.uint8))

    assert len(detections) == 2
    assert detections[0]["class_name"] == "car"
    assert detections[1]["class_name"] == "three_wheeler"

    # Verify compatibility with TrafficAnalyticsPipeline
    pipeline = TrafficAnalyticsPipeline(detector=detector)
    result = pipeline.process_frame(np.zeros((240, 320, 3), dtype=np.uint8), frame_index=0, timestamp=0.0)
    assert result.detection_count == 2
