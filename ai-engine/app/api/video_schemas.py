from typing import Literal

from pydantic import BaseModel, Field

from app.analytics.event_manager import PROTOTYPE_DISCLAIMER
from app.api.schemas import RiskEventResponse

VideoJobStatusLiteral = Literal["queued", "processing", "completed", "failed"]


class VideoUploadResponse(BaseModel):
    job_id: str
    filename: str
    status: VideoJobStatusLiteral
    message: str


class VideoJobStatusResponse(BaseModel):
    job_id: str
    filename: str
    status: VideoJobStatusLiteral
    frames_processed: int = 0
    total_frames: int = 0
    progress_percent: float = 0.0
    error: str | None = None


class VideoJobResultsResponse(BaseModel):
    job_id: str
    status: VideoJobStatusLiteral
    frames_processed: int = 0
    events_detected: int = 0
    event_ids: list[str] = Field(default_factory=list)
    events: list[RiskEventResponse] = Field(default_factory=list)
    prototype_disclaimer: str = PROTOTYPE_DISCLAIMER


class VideoJobListResponse(BaseModel):
    items: list[VideoJobStatusResponse]
    total: int
    page: int
    page_size: int
