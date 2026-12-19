import os
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
import pytest

from app.analytics import ManagedRiskEvent, MongoRiskEventRepository
from app.api.events import get_event_repository
from app.db.mongo import MongoConnectionManager, MongoSettings
from app.main import app


def _sample_event(event_id: str = "evt_000001", risk_level: str = "high") -> ManagedRiskEvent:
    return ManagedRiskEvent(
        event_id=event_id,
        track_id_a=1,
        track_id_b=2,
        class_a="car",
        class_b="truck",
        state="detected",
        risk_level=risk_level,
        first_frame=0,
        last_frame=2,
        start_timestamp=10.0,
        last_seen_timestamp=10.5,
        observation_count=3,
        measurements={"center_distance_px": 40.0, "ttc_seconds": 1.1},
        evidence_refs=[{"frame_index": 0, "exists": False}],
    )


def test_mongo_settings_from_env(monkeypatch):
    monkeypatch.setenv("NAZAR_MONGODB_URI", "mongodb://example-host:27017")
    monkeypatch.setenv("NAZAR_MONGODB_DB", "nazar_test")
    monkeypatch.setenv("NAZAR_MONGODB_COLLECTION", "events_test")
    monkeypatch.setenv("NAZAR_MONGODB_TIMEOUT_MS", "1500")

    settings = MongoSettings.from_env()
    assert settings.uri == "mongodb://example-host:27017"
    assert settings.database == "nazar_test"
    assert settings.collection == "events_test"
    assert settings.timeout_ms == 1500


def test_mocked_mongo_connection_indexes_and_reconnection(monkeypatch):
    collection = MagicMock()
    db = {"risk_events": collection, "video_jobs": MagicMock()}
    client = MagicMock()
    client.__getitem__.return_value = db
    client.admin.command.return_value = {"ok": 1}

    fake_pymongo = SimpleNamespace(MongoClient=MagicMock(return_value=client))
    monkeypatch.setitem(sys.modules, "pymongo", fake_pymongo)

    manager = MongoConnectionManager(
        MongoSettings(uri="mongodb://localhost:27017", database="nazar", collection="risk_events")
    )
    repo = manager.connect()
    assert repo is not None
    assert manager.ping() is True
    assert collection.create_index.call_count == 5

    # Simulate disconnection and reconnection
    client.admin.command.side_effect = ConnectionError("lost")
    assert manager.ping() is False

    client.admin.command.side_effect = None
    client.admin.command.return_value = {"ok": 1}
    reconnected = manager.reconnect()
    assert reconnected is not None
    manager.close()
    assert manager.repository is None


def test_save_and_retrieve_through_api_across_simulated_restart():
    backing_store: dict[str, dict] = {}

    class _FakeCursor:
        def __init__(self, docs):
            self._docs = docs

        def skip(self, n):
            self._docs = self._docs[n:]
            return self

        def limit(self, n):
            self._docs = self._docs[:n]
            return self

        def __iter__(self):
            return iter(self._docs)

    class _FakeCollection:
        def create_index(self, *args, **kwargs):
            return "idx"

        def update_one(self, filt, update, upsert=False):
            eid = filt["event_id"]
            if "$set" in update:
                if eid in backing_store:
                    backing_store[eid].update(update["$set"])
                    return SimpleNamespace(matched_count=1)
                if upsert:
                    backing_store[eid] = dict(update["$set"])
                    return SimpleNamespace(matched_count=1)
            return SimpleNamespace(matched_count=0)

        def find_one(self, filt, proj=None):
            doc = backing_store.get(filt["event_id"])
            return dict(doc) if doc else None

        def count_documents(self, query):
            return len(backing_store)

        def find(self, query, proj=None):
            return _FakeCursor([dict(d) for d in backing_store.values()])

    # First "process" saves event
    repo1 = MongoRiskEventRepository(_FakeCollection())
    repo1.save_event(_sample_event("evt_000001"))

    # Simulated API "restart" with fresh repository instance on same backing store
    repo2 = MongoRiskEventRepository(_FakeCollection())
    app.dependency_overrides[get_event_repository] = lambda: repo2
    client = TestClient(app)

    try:
        res = client.get("/api/events/evt_000001")
        assert res.status_code == 200
        assert res.json()["event_id"] == "evt_000001"

        upd = client.patch("/api/events/evt_000001/status", json={"status": "resolved"})
        assert upd.status_code == 200
        assert backing_store["evt_000001"]["state"] == "resolved"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.integration
def test_live_mongodb_persistence_and_api_retrieval():
    uri = os.getenv("NAZAR_MONGODB_URI")
    if not uri:
        pytest.skip("NAZAR_MONGODB_URI is not set")
    pymongo = pytest.importorskip("pymongo")

    manager = MongoConnectionManager(
        MongoSettings(
            uri=uri,
            database=os.getenv("NAZAR_MONGODB_DB", "nazar_test"),
            collection="risk_events_integration_test",
        )
    )
    repo = manager.connect()
    if repo is None:
        pytest.skip(f"Live MongoDB unavailable: {manager.last_error}")

    try:
        repo.save_event(_sample_event("evt_live_001"))
        app.dependency_overrides[get_event_repository] = lambda: repo
        client = TestClient(app)
        res = client.get("/api/events/evt_live_001")
        assert res.status_code == 200
        assert res.json()["event_id"] == "evt_live_001"
    finally:
        app.dependency_overrides.clear()
        if manager.client is not None:
            manager.client[manager.settings.database]["risk_events_integration_test"].drop()
        manager.close()
