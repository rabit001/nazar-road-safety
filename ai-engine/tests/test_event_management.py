import json
import math
import pytest

from app.analytics import (
    EventManagerConfig,
    EvidenceManager,
    RiskEvent,
    RiskEventManager,
    serialize_event,
    serialize_events,
    validate_event_data,
)


def _raw_event(
    track_id_a: int = 1,
    track_id_b: int = 2,
    frame_index: int = 0,
    timestamp: float | None = 0.0,
    risk_level: str = "medium",
) -> RiskEvent:
    return RiskEvent(
        event_id="risk_000001",
        track_id_a=track_id_a,
        track_id_b=track_id_b,
        frame_index=frame_index,
        timestamp=timestamp,
        risk_level=risk_level,
        center_distance_px=45.0,
        bbox_gap_px=15.0,
        ttc_seconds=1.8,
        trajectories_intersect=True,
        evidence={"reason": "approaching_with_moderate_ttc"},
    )


def test_event_creation_and_updates_and_duplicate_suppression(tmp_path):
    frame_file = tmp_path / "frame_0.jpg"
    frame_file.write_bytes(b"fake-jpg")

    manager = RiskEventManager()
    events = manager.ingest(
        [_raw_event(1, 2, frame_index=0, timestamp=0.0, risk_level="medium")],
        frame_index=0,
        timestamp=0.0,
        class_map={1: "car", 2: "truck"},
        frame_path=str(frame_file),
    )
    assert len(events) == 1
    ev = events[0]
    assert ev.event_id == "evt_000001"
    assert ev.state == "detected"
    assert ev.class_a == "car"
    assert ev.class_b == "truck"
    assert ev.start_timestamp == 0.0
    assert ev.evidence_refs[0]["exists"] is True

    # Consecutive observation for same pair (even reversed IDs) updates existing event
    events = manager.ingest(
        [_raw_event(2, 1, frame_index=1, timestamp=0.5, risk_level="high")],
        frame_index=1,
        timestamp=0.5,
    )
    assert len(events) == 1
    assert events[0].event_id == "evt_000001"
    assert events[0].state == "active"
    assert events[0].risk_level == "high"
    assert events[0].last_seen_timestamp == 0.5
    assert events[0].observation_count == 2


def test_event_resolution_after_missed_frames():
    manager = RiskEventManager(EventManagerConfig(resolve_after_missed_frames=2))
    manager.ingest([_raw_event(1, 2, frame_index=0, timestamp=0.0)], frame_index=0, timestamp=0.0)
    manager.ingest([], frame_index=1, timestamp=0.5)
    assert manager.get_active_events()[0].state == "detected"

    manager.ingest([], frame_index=2, timestamp=1.0)
    assert manager.get_active_events() == []
    assert manager.get_all_events()[0].state == "resolved"


def test_multiple_independent_events():
    manager = RiskEventManager()
    events = manager.ingest(
        [
            _raw_event(1, 2, frame_index=0, timestamp=0.0),
            _raw_event(3, 4, frame_index=0, timestamp=0.0),
        ],
        frame_index=0,
        timestamp=0.0,
    )
    assert len(events) == 2
    assert events[0].event_id != events[1].event_id


def test_json_serialization_and_validation():
    manager = RiskEventManager()
    events = manager.ingest(
        [_raw_event(1, 2, frame_index=0, timestamp=0.0)],
        frame_index=0,
        timestamp=0.0,
    )
    payload = serialize_event(events[0])
    parsed = json.loads(payload)
    assert parsed["event_id"] == "evt_000001"
    assert "prototype_disclaimer" in parsed

    array_payload = serialize_events(events)
    assert len(json.loads(array_payload)) == 1


def test_invalid_event_data_raises():
    with pytest.raises(ValueError, match="Missing required event field"):
        validate_event_data({"event_id": "evt_1"})
    with pytest.raises(ValueError, match="Invalid event state"):
        validate_event_data(
            {
                "event_id": "evt_1",
                "track_id_a": 1,
                "track_id_b": 2,
                "state": "bogus",
                "risk_level": "low",
                "first_frame": 0,
                "last_frame": 0,
                "prototype_disclaimer": "test",
            }
        )


def test_missing_evidence_and_invalid_timestamps():
    ev_mgr = EvidenceManager()
    ref = ev_mgr.record("evt_1", frame_index=0, timestamp=None, frame_path="/nonexistent/frame.jpg")
    assert ref.exists is False
    assert ref.note == "frame_file_missing"

    manager = RiskEventManager()
    events = manager.ingest(
        [_raw_event(1, 2, frame_index=0, timestamp=math.nan)],
        frame_index=0,
        timestamp=math.nan,
    )
    assert events[0].start_timestamp is None
    assert events[0].last_seen_timestamp is None


def test_event_retention_cleanup():
    manager = RiskEventManager(
        EventManagerConfig(
            resolve_after_missed_frames=1,
            max_retained_events=1,
        )
    )
    manager.ingest([_raw_event(1, 2, frame_index=0, timestamp=0.0)], frame_index=0, timestamp=0.0)
    manager.ingest([], frame_index=1, timestamp=1.0)  # resolves evt_000001
    manager.ingest([_raw_event(3, 4, frame_index=2, timestamp=2.0)], frame_index=2, timestamp=2.0)

    all_events = manager.get_all_events()
    assert len(all_events) == 1
    assert all_events[0].track_id_a == 3
