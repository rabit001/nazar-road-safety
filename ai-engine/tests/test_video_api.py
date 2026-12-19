from pathlib import Path
from unittest.mock import MagicMock

import cv2
from fastapi.testclient import TestClient
import numpy as np

from app.analytics import InMemoryRiskEventRepository
from app.api.events import get_event_repository
from app.api.video_jobs import VideoJobManager, VideoProcessingConfig
from app.api.videos import get_video_job_manager, get_video_pipeline
from app.main import app
from app.pipeline import TrafficAnalyticsPipeline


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


def test_video_upload_processing_status_and_results(tmp_path):
    video_bytes = _create_tiny_video(tmp_path / "sample.mp4", num_frames=4)
    repo = InMemoryRiskEventRepository()
    manager = VideoJobManager(
        VideoProcessingConfig(
            upload_dir=tmp_path / "uploads",
            frame_sample_interval=1,
            max_frames_to_process=10,
        )
    )
    # Mock detector returning two approaching boxes across frames
    step = {"count": 0}

    def _mock_detector(frame):
        i = step["count"]
        step["count"] += 1
        return [
            {"class_id": 2, "class_name": "car", "confidence": 0.9, "bbox": [i * 5, 10, 30 + i * 5, 40]},
            {"class_id": 2, "class_name": "car", "confidence": 0.9, "bbox": [50 - i * 5, 10, 80 - i * 5, 40]},
        ]

    pipeline = TrafficAnalyticsPipeline(detector=_mock_detector, repository=repo)

    app.dependency_overrides[get_event_repository] = lambda: repo
    app.dependency_overrides[get_video_job_manager] = lambda: manager
    app.dependency_overrides[get_video_pipeline] = lambda: pipeline
    client = TestClient(app)

    try:
        res = client.post(
            "/api/videos/upload",
            files={"file": ("traffic.mp4", video_bytes, "video/mp4")},
        )
        assert res.status_code == 202
        body = res.json()
        job_id = body["job_id"]
        assert body["filename"] == "traffic.mp4"
        assert "uploads" not in str(body)

        status_res = client.get(f"/api/videos/jobs/{job_id}")
        assert status_res.status_code == 200
        status_body = status_res.json()
        assert status_body["status"] == "completed"
        assert status_body["frames_processed"] == 4
        assert status_body["progress_percent"] == 100.0

        results_res = client.get(f"/api/videos/jobs/{job_id}/results")
        assert results_res.status_code == 200
        results_body = results_res.json()
        assert results_body["frames_processed"] == 4
        assert "prototype_disclaimer" in results_body
    finally:
        app.dependency_overrides.clear()


def test_invalid_video_upload_and_missing_job_404(tmp_path):
    manager = VideoJobManager(VideoProcessingConfig(upload_dir=tmp_path / "uploads"))
    repo = InMemoryRiskEventRepository()
    app.dependency_overrides[get_event_repository] = lambda: repo
    app.dependency_overrides[get_video_job_manager] = lambda: manager
    client = TestClient(app)

    try:
        bad_ext = client.post(
            "/api/videos/upload",
            files={"file": ("notes.txt", b"hello", "text/plain")},
        )
        assert bad_ext.status_code == 400

        bad_video = client.post(
            "/api/videos/upload",
            files={"file": ("corrupt.mp4", b"not-a-real-video", "video/mp4")},
        )
        assert bad_video.status_code == 400
        assert list((tmp_path / "uploads").glob("*")) == []

        assert client.get("/api/videos/jobs/job_missing").status_code == 404
        assert client.get("/api/videos/jobs/job_missing/results").status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_interrupted_processing_marks_job_failed(tmp_path):
    video_bytes = _create_tiny_video(tmp_path / "sample.mp4", num_frames=2)
    manager = VideoJobManager(VideoProcessingConfig(upload_dir=tmp_path / "uploads"))
    job = manager.validate_and_store_upload("sample.mp4", video_bytes)

    failing_pipeline = MagicMock()
    failing_pipeline.repository = None
    failing_pipeline.process_frame.side_effect = RuntimeError("Simulated crash")

    result = manager.process_job(job["job_id"], failing_pipeline)
    assert result["status"] == "failed"
    assert result["error"] == "Processing failed: RuntimeError"
