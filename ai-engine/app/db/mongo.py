"""MongoDB connection management for NAZAR M7.1.

Reads connection settings from environment variables without hardcoding
or logging credentials.
"""

from dataclasses import dataclass
import os
from typing import Any

from app.analytics.event_repository import (
    DatabaseUnavailableError,
    MongoRiskEventRepository,
)


@dataclass(slots=True)
class MongoSettings:
    uri: str | None = None
    database: str = "nazar"
    collection: str = "risk_events"
    job_collection: str = "video_jobs"
    timeout_ms: int = 2000

    @classmethod
    def from_env(cls) -> "MongoSettings":
        try:
            from dotenv import load_dotenv

            load_dotenv(override=False)
        except ImportError:
            pass

        timeout_raw = os.getenv("NAZAR_MONGODB_TIMEOUT_MS", "2000")
        try:
            timeout_ms = max(100, int(timeout_raw))
        except ValueError:
            timeout_ms = 2000

        return cls(
            uri=os.getenv("NAZAR_MONGODB_URI") or None,
            database=os.getenv("NAZAR_MONGODB_DB", "nazar"),
            collection=os.getenv("NAZAR_MONGODB_COLLECTION", "risk_events"),
            job_collection=os.getenv("NAZAR_MONGODB_JOB_COLLECTION", "video_jobs"),
            timeout_ms=timeout_ms,
        )


class MongoConnectionManager:
    """Manages MongoClient lifecycle and MongoRiskEventRepository."""

    def __init__(self, settings: MongoSettings | None = None) -> None:
        self.settings = settings or MongoSettings.from_env()
        self.client: Any | None = None
        self.repository: MongoRiskEventRepository | None = None
        self.job_repository: MongoVideoJobRepository | None = None
        self.last_error: str | None = None

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.uri)

    def connect(self) -> MongoRiskEventRepository | None:
        if not self.settings.uri:
            self.last_error = "not_configured"
            return None

        try:
            import pymongo
        except ImportError as exc:
            self.last_error = "pymongo_not_installed"
            raise DatabaseUnavailableError("pymongo is not installed") from exc

        try:
            self.client = pymongo.MongoClient(
                self.settings.uri,
                serverSelectionTimeoutMS=self.settings.timeout_ms,
            )
            self.client.admin.command("ping")
            db = self.client[self.settings.database]
            collection = db[self.settings.collection]
            repo = MongoRiskEventRepository(collection)
            repo.ensure_indexes()
            from app.api.video_repository import MongoVideoJobRepository

            job_repo = MongoVideoJobRepository(db[self.settings.job_collection])
            job_repo.ensure_indexes()
            self.repository = repo
            self.job_repository = job_repo
            self.last_error = None
            return repo
        except Exception as exc:
            self.repository = None
            self.job_repository = None
            self.last_error = type(exc).__name__
            return None

    def ping(self) -> bool:
        if self.client is None:
            return False
        try:
            self.client.admin.command("ping")
            return True
        except Exception:
            return False

    def reconnect(self) -> MongoRiskEventRepository | None:
        self.close()
        return self.connect()

    def close(self) -> None:
        if self.client is not None:
            try:
                self.client.close()
            except Exception:
                pass
        self.client = None
        self.repository = None
        self.job_repository = None


_mongo_manager = MongoConnectionManager()


def get_mongo_manager() -> MongoConnectionManager:
    return _mongo_manager
