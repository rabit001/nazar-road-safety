from pathlib import Path
from unittest.mock import MagicMock

import cv2
from fastapi.testclient import TestClient
import numpy as np
import pytest

from app.analytics import DatabaseUnavailableError, InMemoryRiskEventRepository
from app.api.events import get_event_repository
from app.api.video_jobs import VideoJobManager, VideoProcessingConfig
from app.api.video_repository import InMemoryVideoJobRepository, MongoVideoJobRepository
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


def test_job_creation_progress_completion_and_restart_restoration(tmp_path):
    video_bytes = _create_tiny_video(tmp_path / "sample.mp4", num_frames=3)
    job_repo = InMemoryVideoJobRepository()
    job_repo.ensure_indexes()
    assert job_repo.indexes_created is True

    mgr1 = VideoJobManager(
        VideoProcessingConfig(upload_dir=tmp_path / "uploads"),
        repository=job_repo,
    )
    job = mgr1.validate_and_store_upload("sample.mp4", video_bytes)
    pipeline = TrafficAnalyticsPipeline(repository=InMemoryRiskEventRepository())
    done = mgr1.process_job(job["job_id"], pipeline)
    assert done["status"] == "completed"
    assert done["frames_processed"] == 3
    assert done["progress_percent"] == 100.0

    # Simulated API restart: new VideoJobManager sharing the same repository
    mgr2 = VideoJobManager(
        VideoProcessingConfig(upload_dir=tmp_path / "uploads"),
        repository=job_repo,
    )
    restored = mgr2.get_job(job["job_id"])
    assert restored is not None
    assert restored["status"] == "completed"
    assert restored["frames_processed"] == 3


def test_duplicate_processing_prevention(tmp_path):
    video_bytes = _create_tiny_video(tmp_path / "sample.mp4", num_frames=2)
    job_repo = InMemoryVideoJobRepository()
    mgr = VideoJobManager(
        VideoProcessingConfig(upload_dir=tmp_path / "uploads"),
        repository=job_repo,
    )
    job = mgr.validate_and_store_upload("sample.mp4", video_bytes)
    pipeline = TrafficAnalyticsPipeline(repository=InMemoryRiskEventRepository())
    first = mgr.process_job(job["job_id"], pipeline)
    assert first["status"] == "completed"

    # Second call should be a no-op
    failing_pipeline = MagicMock()
    second = mgr.process_job(job["job_id"], failing_pipeline)
    assert second["status"] == "completed"
    failing_pipeline.process_frame.assert_not_called()


def test_pagination_and_retry_behavior(tmp_path):
    video_bytes = _create_tiny_video(tmp_path / "sample.mp4", num_frames=2)
    job_repo = InMemoryVideoJobRepository()
    mgr = VideoJobManager(
        VideoProcessingConfig(upload_dir=tmp_path / "uploads"),
        repository=job_repo,
    )
    j1 = mgr.validate_and_store_upload("a.mp4", video_bytes)
    j2 = mgr.validate_and_store_upload("b.mp4", video_bytes)
    j3 = mgr.validate_and_store_upload("c.mp4", video_bytes)

    failing_pipeline = MagicMock()
    failing_pipeline.repository = None
    failing_pipeline.process_frame.side_effect = RuntimeError("boom")
    mgr.process_job(j1["job_id"], failing_pipeline)

    app.dependency_overrides[get_event_repository] = lambda: InMemoryRiskEventRepository()
    app.dependency_overrides[get_video_job_manager] = lambda: mgr
    app.dependency_overrides[get_video_pipeline] = lambda: TrafficAnalyticsPipeline()
    client = TestClient(app)

    try:
        page1 = client.get("/api/videos/jobs?page=1&page_size=2")
        assert page1.status_code == 200
        assert page1.json()["total"] == 3
        assert len(page1.json()["items"]) == 2

        retry_res = client.post(f"/api/videos/jobs/{j1['job_id']}/retry")
        assert retry_res.status_code == 200
        assert mgr.get_job(j1["job_id"])["status"] == "completed"

        # Non-failed job cannot be retried
        conflict = client.post(f"/api/videos/jobs/{j2['job_id']}/retry")
        assert conflict.status_code == 409
    finally:
        app.dependency_overrides.clear()


def test_mongo_video_job_repository_indexes_and_db_unavailable():
    collection = MagicMock()
    repo = MongoVideoJobRepository(collection)
    repo.ensure_indexes()
    assert collection.create_index.call_count == 3

    collection.update_one.side_effect = ConnectionError("DB down")
    with pytest.raises(DatabaseUnavailableError):
        repo.save_job({"job_id": "job_1", "status": "queued"})
