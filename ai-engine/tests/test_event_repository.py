from unittest.mock import MagicMock
import pytest

from app.analytics import (
    DatabaseUnavailableError,
    InMemoryRiskEventRepository,
    ManagedRiskEvent,
    MongoRiskEventRepository,
)


def _sample_event(
    event_id: str = "evt_000001",
    risk_level: str = "high",
    state: str = "detected",
    start_ts: float = 10.0,
    class_a: str = "car",
    class_b: str = "truck",
) -> ManagedRiskEvent:
    return ManagedRiskEvent(
        event_id=event_id,
        track_id_a=1,
        track_id_b=2,
        class_a=class_a,
        class_b=class_b,
        state=state,
        risk_level=risk_level,
        first_frame=0,
        last_frame=2,
        start_timestamp=start_ts,
        last_seen_timestamp=start_ts + 0.5,
        observation_count=3,
        measurements={"center_distance_px": 42.0, "ttc_seconds": 1.1},
        evidence_refs=[{"frame_index": 0, "frame_path": "frame_0.jpg", "exists": True}],
    )


def test_in_memory_repository_crud_dedup_filtering_and_pagination():
    repo = InMemoryRiskEventRepository()
    repo.ensure_indexes()
    assert repo.indexes_created is True

    # Save & duplicate protection (same event_id overwrites/upserts)
    repo.save_event(_sample_event("evt_000001", risk_level="medium", start_ts=10.0))
    repo.save_event(_sample_event("evt_000001", risk_level="high", start_ts=10.0))
    repo.save_event(_sample_event("evt_000002", risk_level="low", state="resolved", start_ts=20.0, class_a="bus"))
    repo.save_event(_sample_event("evt_000003", risk_level="high", state="active", start_ts=30.0))

    assert repo.get_event("evt_000001")["risk_level"] == "high"
    assert repo.list_events()["total"] == 3

    # Filters
    assert repo.list_events(risk_level="high")["total"] == 2
    assert repo.list_events(status="resolved")["total"] == 1
    assert repo.list_events(object_class="bus")["total"] == 1
    assert repo.list_events(start_timestamp=15.0, end_timestamp=25.0)["total"] == 1

    # Pagination
    page1 = repo.list_events(page=1, page_size=2)
    page2 = repo.list_events(page=2, page_size=2)
    assert len(page1["items"]) == 2
    assert len(page2["items"]) == 1

    # Status updates
    assert repo.update_status("evt_000001", "resolved") is True
    assert repo.get_event("evt_000001")["state"] == "resolved"
    assert repo.update_status("evt_missing", "resolved") is False


def test_mongo_repository_indexes_upsert_and_status_update():
    collection = MagicMock()
    collection.find_one.return_value = _sample_event("evt_000001").to_dict()
    collection.count_documents.return_value = 1
    cursor = MagicMock()
    cursor.skip.return_value = cursor
    cursor.limit.return_value = [_sample_event("evt_000001").to_dict()]
    collection.find.return_value = cursor
    collection.update_one.return_value = MagicMock(matched_count=1)

    repo = MongoRiskEventRepository(collection)
    repo.ensure_indexes()
    assert collection.create_index.call_count == 5

    repo.save_event(_sample_event("evt_000001"))
    collection.update_one.assert_called()

    fetched = repo.get_event("evt_000001")
    assert fetched is not None
    assert fetched["event_id"] == "evt_000001"

    listed = repo.list_events(risk_level="high", page=1, page_size=10)
    assert listed["total"] == 1
    assert len(listed["items"]) == 1

    assert repo.update_status("evt_000001", "active") is True


def test_invalid_records_and_statuses_raise():
    repo = InMemoryRiskEventRepository()
    with pytest.raises(ValueError, match="Missing required event field"):
        repo.save_event({"event_id": "evt_bad"})
    with pytest.raises(ValueError, match="Invalid event status"):
        repo.update_status("evt_000001", "invalid_state")


def test_database_unavailable_handling():
    with pytest.raises(DatabaseUnavailableError):
        MongoRiskEventRepository(None)

    failing_collection = MagicMock()
    failing_collection.update_one.side_effect = ConnectionError("MongoDB down")
    failing_collection.find_one.side_effect = ConnectionError("MongoDB down")

    repo = MongoRiskEventRepository(failing_collection)
    with pytest.raises(DatabaseUnavailableError):
        repo.save_event(_sample_event("evt_000001"))
    with pytest.raises(DatabaseUnavailableError):
        repo.get_event("evt_000001")
