from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from app.analytics import (
    DatabaseUnavailableError,
    InMemoryRiskEventRepository,
    ManagedRiskEvent,
)
from app.api.events import get_event_repository
from app.main import app


def _seed_repo() -> InMemoryRiskEventRepository:
    repo = InMemoryRiskEventRepository()
    repo.save_event(
        ManagedRiskEvent(
            event_id="evt_000001",
            track_id_a=1,
            track_id_b=2,
            class_a="car",
            class_b="truck",
            state="detected",
            risk_level="high",
            first_frame=0,
            last_frame=2,
            start_timestamp=10.0,
            last_seen_timestamp=10.5,
            observation_count=3,
            measurements={"center_distance_px": 40.0, "ttc_seconds": 1.1},
            evidence_refs=[{"frame_index": 0, "exists": False}],
        )
    )
    repo.save_event(
        ManagedRiskEvent(
            event_id="evt_000002",
            track_id_a=3,
            track_id_b=4,
            class_a="bus",
            class_b="car",
            state="resolved",
            risk_level="low",
            first_frame=5,
            last_frame=6,
            start_timestamp=20.0,
            last_seen_timestamp=20.5,
            observation_count=2,
            measurements={"center_distance_px": 95.0, "ttc_seconds": None},
            evidence_refs=[],
        )
    )
    return repo


def test_list_events_filters_and_pagination():
    repo = _seed_repo()
    app.dependency_overrides[get_event_repository] = lambda: repo
    client = TestClient(app)

    try:
        res = client.get("/api/events?page=1&page_size=1")
        assert res.status_code == 200
        body = res.json()
        assert body["total"] == 2
        assert len(body["items"]) == 1

        res_filtered = client.get("/api/events?risk_level=high&status=detected&object_class=truck")
        assert res_filtered.status_code == 200
        assert res_filtered.json()["total"] == 1
        assert res_filtered.json()["items"][0]["event_id"] == "evt_000001"

        res_date = client.get("/api/events?start_timestamp=15&end_timestamp=25")
        assert res_date.status_code == 200
        assert res_date.json()["total"] == 1
        assert res_date.json()["items"][0]["event_id"] == "evt_000002"
    finally:
        app.dependency_overrides.clear()


def test_invalid_filters_return_422():
    repo = _seed_repo()
    app.dependency_overrides[get_event_repository] = lambda: repo
    client = TestClient(app)

    try:
        assert client.get("/api/events?risk_level=extreme").status_code == 422
        assert client.get("/api/events?status=bogus").status_code == 422
        assert client.get("/api/events?start_timestamp=20&end_timestamp=10").status_code == 422
        assert client.get("/api/events?page=0").status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_get_event_details_and_404():
    repo = _seed_repo()
    app.dependency_overrides[get_event_repository] = lambda: repo
    client = TestClient(app)

    try:
        res = client.get("/api/events/evt_000001")
        assert res.status_code == 200
        assert res.json()["event_id"] == "evt_000001"

        missing = client.get("/api/events/evt_999999")
        assert missing.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_update_event_status():
    repo = _seed_repo()
    app.dependency_overrides[get_event_repository] = lambda: repo
    client = TestClient(app)

    try:
        res = client.patch("/api/events/evt_000001/status", json={"status": "resolved"})
        assert res.status_code == 200
        assert res.json() == {"event_id": "evt_000001", "status": "resolved", "updated": True}

        missing = client.patch("/api/events/evt_999999/status", json={"status": "active"})
        assert missing.status_code == 404

        invalid = client.patch("/api/events/evt_000001/status", json={"status": "bad"})
        assert invalid.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_events_summary():
    repo = _seed_repo()
    app.dependency_overrides[get_event_repository] = lambda: repo
    client = TestClient(app)

    try:
        res = client.get("/api/events/summary")
        assert res.status_code == 200
        data = res.json()
        assert data["total_events"] == 2
        assert data["by_risk_level"] == {"high": 1, "low": 1}
        assert data["by_status"] == {"detected": 1, "resolved": 1}
        assert data["by_object_class"] == {"car": 2, "truck": 1, "bus": 1}
    finally:
        app.dependency_overrides.clear()


def test_database_unavailable_returns_503_and_health_reports_unavailable():
    failing_repo = MagicMock()
    failing_repo.list_events.side_effect = DatabaseUnavailableError("DB down")
    failing_repo.get_event.side_effect = DatabaseUnavailableError("DB down")
    failing_repo.update_status.side_effect = DatabaseUnavailableError("DB down")

    app.dependency_overrides[get_event_repository] = lambda: failing_repo
    client = TestClient(app)

    try:
        assert client.get("/api/events").status_code == 503
        assert client.get("/api/events/summary").status_code == 503
        assert client.get("/api/events/evt_000001").status_code == 503
        assert client.patch("/api/events/evt_000001/status", json={"status": "active"}).status_code == 503

        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "healthy"
        assert health.json()["database"] == "unavailable"
    finally:
        app.dependency_overrides.clear()
