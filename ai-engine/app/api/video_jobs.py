from dataclasses import dataclass
from pathlib import Path
import time
from typing import Any
from uuid import uuid4

import cv2

from app.analytics.event_repository import (
    DatabaseUnavailableError,
    RiskEventRepository,
)
from app.api.video_repository import VideoJobRepository
from app.pipeline.traffic_pipeline import TrafficAnalyticsPipeline


@dataclass(slots=True)
class VideoProcessingConfig:
    """Configuration for uploaded video validation, frame sampling, and retention."""

    upload_dir: Path = Path("data/uploads")
    allowed_extensions: tuple[str, ...] = (".mp4", ".avi", ".mov", ".mkv")
    max_file_size_bytes: int = 100 * 1024 * 1024
    frame_sample_interval: int = 1
    max_frames_to_process: int = 300
    cleanup_uploaded_file_on_error: bool = True
    retention_seconds: float | None = None


class VideoJobManager:
    """Manages uploaded video validation, persistent job state, and frame-by-frame processing."""

    def __init__(
        self,
        config: VideoProcessingConfig | None = None,
        repository: VideoJobRepository | None = None,
    ) -> None:
        self.config = config or VideoProcessingConfig()
        self.config.upload_dir.mkdir(parents=True, exist_ok=True)
        self.repository = repository
        self._jobs: dict[str, dict[str, Any]] = {}
        self._job_paths: dict[str, Path] = {}

    def _persist_job(self, job_record: dict[str, Any]) -> None:
        if self.repository is None:
            return
        try:
            self.repository.save_job(job_record)
        except DatabaseUnavailableError:
            # Keep in-memory state intact without corrupting job execution
            pass

    def validate_and_store_upload(self, filename: str, content: bytes) -> dict[str, Any]:
        safe_name = Path(filename or "upload.mp4").name
        ext = Path(safe_name).suffix.lower()
        if ext not in self.config.allowed_extensions:
            raise ValueError(f"Unsupported video extension: {ext or '(none)'}")

        if not content:
            raise ValueError("Uploaded video file is empty")
        if len(content) > self.config.max_file_size_bytes:
            raise ValueError("Uploaded video exceeds maximum allowed size")

        job_id = f"job_{uuid4().hex[:12]}"
        dest_path = self.config.upload_dir / f"{job_id}{ext}"
        dest_path.write_bytes(content)

        cap = cv2.VideoCapture(str(dest_path))
        try:
            if not cap.isOpened():
                if self.config.cleanup_uploaded_file_on_error and dest_path.exists():
                    dest_path.unlink(missing_ok=True)
                raise ValueError("Uploaded file is not a readable video")
            total_frames = max(0, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
        finally:
            cap.release()

        now = time.time()
        job_record = {
            "job_id": job_id,
            "filename": safe_name,
            "video_ref": f"{job_id}{ext}",
            "status": "queued",
            "frames_processed": 0,
            "total_frames": total_frames,
            "progress_percent": 0.0,
            "error": None,
            "event_ids": [],
            "events": [],
            "created_at": now,
            "updated_at": now,
        }
        self._jobs[job_id] = job_record
        self._job_paths[job_id] = dest_path
        self._persist_job(job_record)
        return dict(job_record)

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        job = self._jobs.get(job_id)
        if job is not None:
            return dict(job)
        if self.repository is not None:
            try:
                stored = self.repository.get_job(job_id)
                if stored is not None:
                    self._jobs[job_id] = stored
                    video_ref = stored.get("video_ref")
                    if video_ref:
                        self._job_paths[job_id] = self.config.upload_dir / str(video_ref)
                    return dict(stored)
            except DatabaseUnavailableError:
                return None
        return None

    def list_jobs(
        self,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        if self.repository is not None:
            return self.repository.list_jobs(status=status, page=page, page_size=page_size)
        items = [
            dict(j)
            for j in self._jobs.values()
            if status is None or j.get("status") == status
        ]
        total = len(items)
        start = (page - 1) * page_size
        return {
            "items": items[start : start + page_size],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    def retry_job(self, job_id: str) -> dict[str, Any]:
        job = self.get_job(job_id)
        if job is None:
            raise KeyError(f"Unknown job_id: {job_id}")
        if job["status"] != "failed":
            raise ValueError(f"Only failed jobs can be retried (current: {job['status']})")
        video_path = self._job_paths.get(job_id)
        if video_path is None or not video_path.exists():
            raise ValueError("Video file for failed job is no longer available")

        job["status"] = "queued"
        job["error"] = None
        job["frames_processed"] = 0
        job["progress_percent"] = 0.0
        job["updated_at"] = time.time()
        self._jobs[job_id] = job
        self._persist_job(job)
        return dict(job)

    def cleanup_expired_jobs(self) -> int:
        if self.config.retention_seconds is None or self.repository is None:
            return 0
        cutoff = time.time() - self.config.retention_seconds
        try:
            return self.repository.delete_expired_jobs(cutoff)
        except DatabaseUnavailableError:
            return 0

    def process_job(
        self,
        job_id: str,
        pipeline: TrafficAnalyticsPipeline,
        repository: RiskEventRepository | None = None,
    ) -> dict[str, Any]:
        job = self._jobs.get(job_id) or self.get_job(job_id)
        video_path = self._job_paths.get(job_id)
        if job is None or video_path is None:
            raise KeyError(f"Unknown job_id: {job_id}")

        # Prevent duplicate processing of the same job
        if job["status"] in ("processing", "completed"):
            return dict(job)

        if repository is not None and pipeline.repository is None:
            pipeline.repository = repository

        job["status"] = "processing"
        job["updated_at"] = time.time()
        self._persist_job(job)

        cap = cv2.VideoCapture(str(video_path))
        seen_events: dict[str, dict[str, Any]] = {}
        frames_processed = 0

        try:
            if not cap.isOpened():
                raise ValueError("Unable to open stored video for processing")

            fps = cap.get(cv2.CAP_PROP_FPS)
            fps = fps if fps and fps > 0 else 30.0
            frame_idx = 0

            while frames_processed < self.config.max_frames_to_process:
                success, frame = cap.read()
                if not success:
                    break

                if frame_idx % self.config.frame_sample_interval == 0:
                    timestamp = round(frame_idx / fps, 4)
                    result = pipeline.process_frame(
                        frame=frame,
                        frame_index=frame_idx,
                        timestamp=timestamp,
                    )
                    for ev in result.managed_events:
                        seen_events[ev.event_id] = ev.to_dict()
                    frames_processed += 1
                    job["frames_processed"] = frames_processed
                    if job["total_frames"] > 0:
                        job["progress_percent"] = min(
                            100.0, round((frames_processed / job["total_frames"]) * 100.0, 2)
                        )
                    job["updated_at"] = time.time()
                    self._persist_job(job)

                frame_idx += 1

            job["status"] = "completed"
            job["progress_percent"] = 100.0
            job["event_ids"] = list(seen_events.keys())
            job["events"] = list(seen_events.values())
            job["updated_at"] = time.time()
            self._persist_job(job)
        except Exception as exc:
            job["status"] = "failed"
            job["error"] = f"Processing failed: {type(exc).__name__}"
            job["updated_at"] = time.time()
            self._persist_job(job)
        finally:
            cap.release()

        return dict(job)
