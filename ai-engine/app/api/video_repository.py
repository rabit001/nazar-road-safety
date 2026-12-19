"""Persistent video job repository abstraction for NAZAR M7.3.

Stores lightweight job metadata and video references (never video blobs).
"""

from abc import ABC, abstractmethod
from typing import Any

from app.analytics.event_repository import DatabaseUnavailableError

_VALID_JOB_STATES = {"queued", "processing", "completed", "failed"}


class VideoJobRepository(ABC):
    """Abstract repository for persistent video processing job metadata."""

    @abstractmethod
    def ensure_indexes(self) -> None:
        """Create indexes for job_id, status/state, and created_at."""

    @abstractmethod
    def save_job(self, job: dict[str, Any]) -> dict[str, Any]:
        """Persist or update a video job record."""

    @abstractmethod
    def get_job(self, job_id: str) -> dict[str, Any] | None:
        """Retrieve a video job by job_id."""

    @abstractmethod
    def list_jobs(
        self,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """Retrieve paginated video job history."""

    @abstractmethod
    def delete_expired_jobs(self, cutoff_timestamp: float) -> int:
        """Delete completed/failed jobs older than cutoff_timestamp."""


class MongoVideoJobRepository(VideoJobRepository):
    """MongoDB-backed VideoJobRepository using a PyMongo-compatible collection."""

    def __init__(self, collection: Any) -> None:
        if collection is None:
            raise DatabaseUnavailableError("MongoDB collection is not initialized")
        self.collection = collection

    def ensure_indexes(self) -> None:
        try:
            self.collection.create_index("job_id", unique=True)
            self.collection.create_index("status")
            self.collection.create_index("created_at")
        except Exception as exc:
            raise DatabaseUnavailableError(f"Failed to create job indexes: {exc}") from exc

    def save_job(self, job: dict[str, Any]) -> dict[str, Any]:
        data = dict(job)
        if not data.get("job_id"):
            raise ValueError("job_id is required")
        if data.get("status") not in _VALID_JOB_STATES:
            raise ValueError(f"Invalid job status: {data.get('status')}")
        try:
            self.collection.update_one(
                {"job_id": data["job_id"]},
                {"$set": data},
                upsert=True,
            )
            return data
        except Exception as exc:
            raise DatabaseUnavailableError(f"Failed to save job: {exc}") from exc

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        if not job_id:
            raise ValueError("job_id must be non-empty")
        try:
            doc = self.collection.find_one({"job_id": job_id}, {"_id": 0})
            return dict(doc) if doc is not None else None
        except Exception as exc:
            raise DatabaseUnavailableError(f"Failed to fetch job: {exc}") from exc

    def list_jobs(
        self,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        if page <= 0 or page_size <= 0:
            raise ValueError("page and page_size must be positive")
        query: dict[str, Any] = {}
        if status is not None:
            if status not in _VALID_JOB_STATES:
                raise ValueError(f"Invalid status filter: {status}")
            query["status"] = status

        skip = (page - 1) * page_size
        try:
            total = self.collection.count_documents(query)
            cursor = self.collection.find(query, {"_id": 0}).skip(skip).limit(page_size)
            items = [dict(doc) for doc in cursor]
            return {
                "items": items,
                "total": total,
                "page": page,
                "page_size": page_size,
            }
        except Exception as exc:
            raise DatabaseUnavailableError(f"Failed to list jobs: {exc}") from exc

    def delete_expired_jobs(self, cutoff_timestamp: float) -> int:
        try:
            res = self.collection.delete_many(
                {
                    "status": {"$in": ["completed", "failed"]},
                    "created_at": {"$lt": float(cutoff_timestamp)},
                }
            )
            return int(getattr(res, "deleted_count", 0))
        except Exception as exc:
            raise DatabaseUnavailableError(f"Failed to delete expired jobs: {exc}") from exc


class InMemoryVideoJobRepository(VideoJobRepository):
    """In-memory VideoJobRepository fallback for local/CPU testing."""

    def __init__(self) -> None:
        self._store: dict[str, dict[str, Any]] = {}
        self.indexes_created = False

    def ensure_indexes(self) -> None:
        self.indexes_created = True

    def save_job(self, job: dict[str, Any]) -> dict[str, Any]:
        data = dict(job)
        if not data.get("job_id"):
            raise ValueError("job_id is required")
        if data.get("status") not in _VALID_JOB_STATES:
            raise ValueError(f"Invalid job status: {data.get('status')}")
        self._store[data["job_id"]] = data
        return dict(data)

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        doc = self._store.get(job_id)
        return dict(doc) if doc is not None else None

    def list_jobs(
        self,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        if page <= 0 or page_size <= 0:
            raise ValueError("page and page_size must be positive")
        if status is not None and status not in _VALID_JOB_STATES:
            raise ValueError(f"Invalid status filter: {status}")

        items = [
            dict(doc)
            for doc in self._store.values()
            if status is None or doc.get("status") == status
        ]
        total = len(items)
        start = (page - 1) * page_size
        return {
            "items": items[start : start + page_size],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    def delete_expired_jobs(self, cutoff_timestamp: float) -> int:
        expired = [
            jid
            for jid, doc in self._store.items()
            if doc.get("status") in ("completed", "failed")
            and doc.get("created_at", 0.0) < cutoff_timestamp
        ]
        for jid in expired:
            del self._store[jid]
        return len(expired)
