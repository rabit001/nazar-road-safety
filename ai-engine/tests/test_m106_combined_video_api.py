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


def _create_tiny_video(path: Path, num_frames: int = 2) -> bytes:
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


def test_combined_missing_vehicle_or_pedestrian_checkpoint_returns_400(tmp_path, monkeypatch):
    video_bytes = _create_tiny_video(tmp_path / "sample.mp4")
    repo = InMemoryRiskEventRepository()
    manager = VideoJobManager(VideoProcessingConfig(upload_dir=tmp_path / "uploads"))

    app.dependency_overrides[get_event_repository] = lambda: repo
    app.dependency_overrides[get_video_job_manager] = lambda: manager
    client = TestClient(app)

    try:
        # Missing vehicle checkpoint
        monkeypatch.delenv("NAZAR_VEHICLE_MODEL_PATH", raising=False)
        monkeypatch.delenv("NAZAR_PEDESTRIAN_MODEL_PATH", raising=False)
        res1 = client.post(
            "/api/videos/upload?detector_type=combined",
            files={"file": ("traffic.mp4", video_bytes, "video/mp4")},
        )
        assert res1.status_code == 400
        assert "not configured or unavailable" in res1.json()["detail"]

        # Vehicle present, missing pedestrian checkpoint
        veh_ckpt = tmp_path / "veh.pt"
        veh_ckpt.write_bytes(b"v")
        monkeypatch.setenv("NAZAR_VEHICLE_MODEL_PATH", str(veh_ckpt))
        with patch("app.detection.vehicle_detector.YOLO"):
            res2 = client.post(
                "/api/videos/upload?detector_type=combined",
                files={"file": ("traffic.mp4", video_bytes, "video/mp4")},
            )
        assert res2.status_code == 400
        assert "not configured or unavailable" in res2.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_combined_detector_video_processing_and_response_contract(tmp_path):
    video_bytes = _create_tiny_video(tmp_path / "sample.mp4", num_frames=2)
    repo = InMemoryRiskEventRepository()
    manager = VideoJobManager(VideoProcessingConfig(upload_dir=tmp_path / "uploads"))

    fake_combined = MagicMock()
    fake_combined.detect.return_value = [
        {"class_id": 0, "class_name": "car", "confidence": 0.9, "bbox": [10, 10, 50, 50]},
        {"class_id": 7, "class_name": "pedestrian", "confidence": 0.25, "bbox": [60, 10, 80, 50]},
    ]

    app.dependency_overrides[get_event_repository] = lambda: repo
    app.dependency_overrides[get_video_job_manager] = lambda: manager
    client = TestClient(app)

    try:
        with patch("app.api.videos.create_detector", return_value=fake_combined) as mock_factory:
            res = client.post(
                "/api/videos/upload?detector_type=combined",
                files={"file": ("traffic.mp4", video_bytes, "video/mp4")},
            )
        assert res.status_code == 202
        mock_factory.assert_called_once_with("combined")
        body = res.json()
        assert set(body.keys()) == {"job_id", "filename", "status", "message"}

        job_id = body["job_id"]
        status_res = client.get(f"/api/videos/jobs/{job_id}")
        assert status_res.status_code == 200
        assert status_res.json()["status"] == "completed"
        assert status_res.json()["frames_processed"] == 2

        results_res = client.get(f"/api/videos/jobs/{job_id}/results")
        assert results_res.status_code == 200
        assert set(results_res.json().keys()) == {
            "job_id",
            "status",
            "frames_processed",
            "events_detected",
            "event_ids",
            "events",
            "prototype_disclaimer",
        }
    finally:
        app.dependency_overrides.clear()
