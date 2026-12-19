"""Persistent risk event repository abstraction for NAZAR M6.5.

No database layer existed in ai-engine, so this module provides:
- `RiskEventRepository`: clean repository interface.
- `MongoRiskEventRepository`: MongoDB-backed implementation using any
  PyMongo-compatible collection, with indexes, upsert deduplication,
  filtering, pagination, and safe disconnection handling.
- `InMemoryRiskEventRepository`: in-memory fallback for local/CPU testing.

Note: Stores prototype image-space risk events and lightweight frame
references only (never complete video files).
"""

from abc import ABC, abstractmethod
from typing import Any

from app.analytics.event_manager import ManagedRiskEvent
from app.analytics.event_serializer import validate_event_data

_VALID_STATUSES = {"detected", "active", "resolved"}


class DatabaseUnavailableError(RuntimeError):
    """Raised when the backing database is disconnected or unreachable."""


class RiskEventRepository(ABC):
    """Abstract repository for persistent prototype risk event storage."""

    @abstractmethod
    def ensure_indexes(self) -> None:
        """Create required indexes for event_id, timestamps, status, and risk_level."""

    @abstractmethod
    def save_event(self, event: ManagedRiskEvent | dict[str, Any]) -> dict[str, Any]:
        """Persist or update a risk event without creating duplicates."""

    @abstractmethod
    def get_event(self, event_id: str) -> dict[str, Any] | None:
        """Retrieve a single risk event by event_id."""

    @abstractmethod
    def list_events(
        self,
        start_timestamp: float | None = None,
        end_timestamp: float | None = None,
        risk_level: str | None = None,
        status: str | None = None,
        object_class: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """Retrieve filtered, paginated risk events."""

    @abstractmethod
    def update_status(self, event_id: str, status: str) -> bool:
        """Update the lifecycle status ('detected', 'active', 'resolved') of an event."""


class MongoRiskEventRepository(RiskEventRepository):
    """MongoDB-backed RiskEventRepository using a PyMongo-compatible collection."""

    def __init__(self, collection: Any) -> None:
        if collection is None:
            raise DatabaseUnavailableError("MongoDB collection is not initialized")
        self.collection = collection

    def ensure_indexes(self) -> None:
        try:
            self.collection.create_index("event_id", unique=True)
            self.collection.create_index("start_timestamp")
            self.collection.create_index("last_seen_timestamp")
            self.collection.create_index("state")
            self.collection.create_index("risk_level")
        except Exception as exc:
            raise DatabaseUnavailableError(f"Failed to create indexes: {exc}") from exc

    def save_event(self, event: ManagedRiskEvent | dict[str, Any]) -> dict[str, Any]:
        data = validate_event_data(event)
        try:
            self.collection.update_one(
                {"event_id": data["event_id"]},
                {"$set": data},
                upsert=True,
            )
            return data
        except Exception as exc:
            raise DatabaseUnavailableError(f"Failed to save event: {exc}") from exc

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        if not event_id or not isinstance(event_id, str):
            raise ValueError("event_id must be a non-empty string")
        try:
            doc = self.collection.find_one({"event_id": event_id}, {"_id": 0})
            return dict(doc) if doc is not None else None
        except Exception as exc:
            raise DatabaseUnavailableError(f"Failed to fetch event: {exc}") from exc

    def list_events(
        self,
        start_timestamp: float | None = None,
        end_timestamp: float | None = None,
        risk_level: str | None = None,
        status: str | None = None,
        object_class: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        if page <= 0:
            raise ValueError("page must be greater than zero")
        if page_size <= 0:
            raise ValueError("page_size must be greater than zero")

        query: dict[str, Any] = {}
        if start_timestamp is not None or end_timestamp is not None:
            ts_filter: dict[str, float] = {}
            if start_timestamp is not None:
                ts_filter["$gte"] = float(start_timestamp)
            if end_timestamp is not None:
                ts_filter["$lte"] = float(end_timestamp)
            query["start_timestamp"] = ts_filter
        if risk_level is not None:
            query["risk_level"] = risk_level
        if status is not None:
            if status not in _VALID_STATUSES:
                raise ValueError(f"Invalid status filter: {status}")
            query["state"] = status
        if object_class is not None:
            query["$or"] = [{"class_a": object_class}, {"class_b": object_class}]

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
            raise DatabaseUnavailableError(f"Failed to list events: {exc}") from exc

    def update_status(self, event_id: str, status: str) -> bool:
        if status not in _VALID_STATUSES:
            raise ValueError(f"Invalid event status: {status}")
        try:
            result = self.collection.update_one(
                {"event_id": event_id},
                {"$set": {"state": status}},
            )
            return bool(getattr(result, "matched_count", 0) > 0)
        except Exception as exc:
            raise DatabaseUnavailableError(f"Failed to update status: {exc}") from exc


class InMemoryRiskEventRepository(RiskEventRepository):
    """In-memory RiskEventRepository fallback for local/CPU testing."""

    def __init__(self) -> None:
        self._store: dict[str, dict[str, Any]] = {}
        self.indexes_created = False

    def ensure_indexes(self) -> None:
        self.indexes_created = True

    def save_event(self, event: ManagedRiskEvent | dict[str, Any]) -> dict[str, Any]:
        data = validate_event_data(event)
        self._store[data["event_id"]] = data
        return dict(data)

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        if not event_id or not isinstance(event_id, str):
            raise ValueError("event_id must be a non-empty string")
        doc = self._store.get(event_id)
        return dict(doc) if doc is not None else None

    def list_events(
        self,
        start_timestamp: float | None = None,
        end_timestamp: float | None = None,
        risk_level: str | None = None,
        status: str | None = None,
        object_class: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        if page <= 0:
            raise ValueError("page must be greater than zero")
        if page_size <= 0:
            raise ValueError("page_size must be greater than zero")
        if status is not None and status not in _VALID_STATUSES:
            raise ValueError(f"Invalid status filter: {status}")

        filtered: list[dict[str, Any]] = []
        for doc in self._store.values():
            ts = doc.get("start_timestamp")
            if start_timestamp is not None and (ts is None or ts < start_timestamp):
                continue
            if end_timestamp is not None and (ts is None or ts > end_timestamp):
                continue
            if risk_level is not None and doc.get("risk_level") != risk_level:
                continue
            if status is not None and doc.get("state") != status:
                continue
            if object_class is not None and object_class not in (
                doc.get("class_a"),
                doc.get("class_b"),
            ):
                continue
            filtered.append(dict(doc))

        total = len(filtered)
        start = (page - 1) * page_size
        end = start + page_size
        return {
            "items": filtered[start:end],
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    def update_status(self, event_id: str, status: str) -> bool:
        if status not in _VALID_STATUSES:
            raise ValueError(f"Invalid event status: {status}")
        doc = self._store.get(event_id)
        if doc is None:
            return False
        doc["state"] = status
        return True
