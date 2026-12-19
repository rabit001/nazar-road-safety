from pathlib import Path
from unittest.mock import MagicMock, patch

import cv2
from fastapi.testclient import TestClient
import numpy as np

from app.analytics import InMemoryRiskEventRepository
from app.api.events import get_event_repository
from app.api.video_jobs import VideoJobManager, VideoProcessingConfig
from app.api.videos import get_video_job_manager
from app.main import app


def _create_tiny_video(path: Path, num_frames: int = 3) -> bytes:
    writer = cv2.VideoWriter(
        str(path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        10.0,
        (64, 64),
    )
    for _ in range(num_frames):
        writer.write(np.zeros((64, 64, 3), dtype=np.uint8))
    writer.release()
    return path.read_bytes()


def test_default_coco_detector_and_invalid_detector_rejected(tmp_path):
    video_bytes = _create_tiny_video(tmp_path / "sample.mp4", num_frames=2)
    repo = InMemoryRiskEventRepository()
    manager = VideoJobManager(VideoProcessingConfig(upload_dir=tmp_path / "uploads"))

    app.dependency_overrides[get_event_repository] = lambda: repo
    app.dependency_overrides[get_video_job_manager] = lambda: manager
    client = TestClient(app)

    try:
        # Default detector_type=coco works without requiring NAZAR_VEHICLE_MODEL_PATH
        ok = client.post(
            "/api/videos/upload",
            files={"file": ("traffic.mp4", video_bytes, "video/mp4")},
        )
        assert ok.status_code == 202

        # Invalid detector_type is rejected
        bad = client.post(
            "/api/videos/upload?detector_type=invalid_model",
            files={"file": ("traffic.mp4", video_bytes, "video/mp4")},
        )
        assert bad.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_missing_vehicle_model_path_handled_safely(tmp_path, monkeypatch):
    monkeypatch.delenv("NAZAR_VEHICLE_MODEL_PATH", raising=False)
    video_bytes = _create_tiny_video(tmp_path / "sample.mp4", num_frames=2)
    repo = InMemoryRiskEventRepository()
    manager = VideoJobManager(VideoProcessingConfig(upload_dir=tmp_path / "uploads"))

    app.dependency_overrides[get_event_repository] = lambda: repo
    app.dependency_overrides[get_video_job_manager] = lambda: manager
    client = TestClient(app)

    try:
        res = client.post(
            "/api/videos/upload?detector_type=vehicle",
            files={"file": ("traffic.mp4", video_bytes, "video/mp4")},
        )
        assert res.status_code == 400
        assert "not configured or unavailable" in res.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_vehicle_detector_selected_and_mocked_detections_reach_pipeline(tmp_path):
    video_bytes = _create_tiny_video(tmp_path / "sample.mp4", num_frames=3)
    repo = InMemoryRiskEventRepository()
    manager = VideoJobManager(VideoProcessingConfig(upload_dir=tmp_path / "uploads"))

    step = {"idx": 0}
    fake_detector = MagicMock()

    def _detect(frame):
        i = step["idx"]
        step["idx"] += 1
        return [
            {"class_id": 0, "class_name": "car", "confidence": 0.9, "bbox": [i * 10, 10, 50 + i * 10, 50]},
            {"class_id": 3, "class_name": "three_wheeler", "confidence": 0.88, "bbox": [120 - i * 10, 10, 160 - i * 10, 50]},
        ]

    fake_detector.detect.side_effect = _detect

    app.dependency_overrides[get_event_repository] = lambda: repo
    app.dependency_overrides[get_video_job_manager] = lambda: manager
    client = TestClient(app)

    try:
        with patch("app.api.videos.create_detector", return_value=fake_detector) as mock_factory:
            res = client.post(
                "/api/videos/upload?detector_type=vehicle",
                files={"file": ("traffic.mp4", video_bytes, "video/mp4")},
            )
        assert res.status_code == 202
        mock_factory.assert_called_once_with("vehicle")
        job_id = res.json()["job_id"]

        status_res = client.get(f"/api/videos/jobs/{job_id}")
        assert status_res.status_code == 200
        assert status_res.json()["status"] == "completed"
        assert status_res.json()["frames_processed"] == 3

        results_res = client.get(f"/api/videos/jobs/{job_id}/results")
        assert results_res.status_code == 200
        assert results_res.json()["frames_processed"] == 3
    finally:
        app.dependency_overrides.clear()
