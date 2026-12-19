from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status

from app.analytics.event_repository import DatabaseUnavailableError, RiskEventRepository
from app.api.events import get_event_repository
from app.api.video_jobs import VideoJobManager
from app.api.video_repository import InMemoryVideoJobRepository
from app.api.video_schemas import (
    VideoJobListResponse,
    VideoJobResultsResponse,
    VideoJobStatusLiteral,
    VideoJobStatusResponse,
    VideoUploadResponse,
)
from app.db.mongo import get_mongo_manager
from app.detection import COMBINED_CLASSES, create_detector
from app.pipeline.traffic_pipeline import TrafficAnalyticsPipeline
from app.tracking import ByteTrackTracker, TrackingConfig

router = APIRouter(
    prefix="/api/videos",
    tags=["Video Processing"],
)

_default_job_manager = VideoJobManager(repository=InMemoryVideoJobRepository())
_mongo_job_manager: VideoJobManager | None = None


def get_video_job_manager() -> VideoJobManager:
    global _mongo_job_manager
    manager = get_mongo_manager()
    if manager.is_configured:
        if manager.job_repository is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Video job database is unavailable",
            )
        if _mongo_job_manager is None or _mongo_job_manager.repository is not manager.job_repository:
            _mongo_job_manager = VideoJobManager(repository=manager.job_repository)
        return _mongo_job_manager
    return _default_job_manager


def get_video_pipeline(
    detector_type: Literal["coco", "vehicle", "combined"] = Query(default="coco"),
    repo: RiskEventRepository = Depends(get_event_repository),
) -> TrafficAnalyticsPipeline:
    if detector_type == "vehicle":
        try:
            detector = create_detector("vehicle")
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vehicle detector model is not configured or unavailable",
            ) from exc
        return TrafficAnalyticsPipeline(detector=detector, repository=repo)
    if detector_type == "combined":
        try:
            detector = create_detector("combined")
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Combined detector models are not configured or unavailable",
            ) from exc
        tracker = ByteTrackTracker(TrackingConfig(target_classes=COMBINED_CLASSES))
        return TrafficAnalyticsPipeline(
            detector=detector,
            tracker=tracker,
            repository=repo,
        )
    return TrafficAnalyticsPipeline(repository=repo)


@router.post(
    "/upload",
    response_model=VideoUploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload a video for traffic analytics processing",
)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    manager: VideoJobManager = Depends(get_video_job_manager),
    pipeline: TrafficAnalyticsPipeline = Depends(get_video_pipeline),
) -> VideoUploadResponse:
    content = await file.read()
    try:
        job = manager.validate_and_store_upload(file.filename or "upload.mp4", content)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    background_tasks.add_task(manager.process_job, job["job_id"], pipeline)
    return VideoUploadResponse(
        job_id=job["job_id"],
        filename=job["filename"],
        status=job["status"],
        message="Video accepted for background processing",
    )


@router.get(
    "/jobs/{job_id}",
    response_model=VideoJobStatusResponse,
    summary="Get video processing job status",
)
def get_job_status(
    job_id: str,
    manager: VideoJobManager = Depends(get_video_job_manager),
) -> VideoJobStatusResponse:
    job = manager.get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video job '{job_id}' not found",
        )
    return VideoJobStatusResponse(**job)


@router.get(
    "/jobs/{job_id}/results",
    response_model=VideoJobResultsResponse,
    summary="Get video processing summary and risk events",
)
def get_job_results(
    job_id: str,
    manager: VideoJobManager = Depends(get_video_job_manager),
) -> VideoJobResultsResponse:
    job = manager.get_job(job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video job '{job_id}' not found",
        )
    return VideoJobResultsResponse(
        job_id=job["job_id"],
        status=job["status"],
        frames_processed=job["frames_processed"],
        events_detected=len(job["events"]),
        event_ids=job["event_ids"],
        events=job["events"],
    )


@router.get(
    "/jobs",
    response_model=VideoJobListResponse,
    summary="List video processing job history",
)
def list_jobs(
    job_status: VideoJobStatusLiteral | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    manager: VideoJobManager = Depends(get_video_job_manager),
) -> VideoJobListResponse:
    try:
        result = manager.list_jobs(status=job_status, page=page, page_size=page_size)
    except DatabaseUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Video job database is unavailable",
        ) from exc
    return VideoJobListResponse(**result)


@router.post(
    "/jobs/{job_id}/retry",
    response_model=VideoJobStatusResponse,
    summary="Retry a failed video processing job",
)
def retry_job(
    job_id: str,
    background_tasks: BackgroundTasks,
    manager: VideoJobManager = Depends(get_video_job_manager),
    pipeline: TrafficAnalyticsPipeline = Depends(get_video_pipeline),
) -> VideoJobStatusResponse:
    try:
        job = manager.retry_job(job_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video job '{job_id}' not found",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    background_tasks.add_task(manager.process_job, job["job_id"], pipeline)
    return VideoJobStatusResponse(**job)
