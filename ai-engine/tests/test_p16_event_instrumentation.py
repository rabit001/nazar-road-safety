"""Regression tests for P16 RiskEventManager lifecycle instrumentation."""

from app.analytics.event_manager import EventManagerConfig, RiskEventManager
from app.analytics.risk_models import RiskEvent


def _make_raw_event(a: int, b: int, level: str = "medium", ts: float = 1.0, frame_index: int = 0) -> RiskEvent:
    return RiskEvent(
        event_id=f"raw_{a}_{b}_{frame_index}",
        track_id_a=a,
        track_id_b=b,
        risk_level=level,
        center_distance_px=50.0,
        bbox_gap_px=10.0,
        ttc_seconds=1.2,
        trajectories_intersect=True,
        frame_index=frame_index,
        timestamp=ts,
        evidence={"source": "test"},
    )


def test_p16_new_event_creation():
    mgr = RiskEventManager()
    mgr.ingest([_make_raw_event(1, 2)], frame_index=0, timestamp=0.0)
    assert mgr.total_events_created == 1
    assert mgr.total_events_updated == 0
    assert mgr.total_events_resolved == 0
    assert mgr.total_events_evicted == 0
    assert mgr.current_retained_events == 1
    assert mgr.active_events == 1
    assert mgr.resolved_events == 0


def test_p16_existing_event_update_and_no_double_create():
    mgr = RiskEventManager()
    mgr.ingest([_make_raw_event(1, 2)], frame_index=0, timestamp=0.0)
    mgr.ingest([_make_raw_event(1, 2)], frame_index=1, timestamp=0.1)
    mgr.ingest([_make_raw_event(1, 2)], frame_index=2, timestamp=0.2)
    assert mgr.total_events_created == 1
    assert mgr.total_events_updated == 2
    assert mgr.current_retained_events == 1
    assert mgr.active_events == 1


def test_p16_event_resolution_and_no_double_resolve():
    mgr = RiskEventManager(EventManagerConfig(resolve_after_missed_frames=3))
    mgr.ingest([_make_raw_event(1, 2)], frame_index=0, timestamp=0.0)
    mgr.ingest([], frame_index=3, timestamp=0.3)
    mgr.ingest([], frame_index=4, timestamp=0.4)
    assert mgr.total_events_resolved == 1
    assert mgr.resolved_events == 1
    assert mgr.active_events == 0


def test_p16_retention_eviction_and_counter_consistency():
    mgr = RiskEventManager(EventManagerConfig(resolve_after_missed_frames=1, max_retained_events=2))
    mgr.ingest([_make_raw_event(1, 2)], frame_index=0, timestamp=0.0)
    mgr.ingest([_make_raw_event(3, 4)], frame_index=1, timestamp=0.1)
    mgr.ingest([_make_raw_event(5, 6)], frame_index=2, timestamp=0.2)
    mgr.ingest([], frame_index=3, timestamp=0.3)
    assert mgr.total_events_created == 3
    assert mgr.total_events_resolved == 3
    assert mgr.total_events_evicted == 1
    assert mgr.current_retained_events == 2
    assert mgr.total_events_created - mgr.total_events_evicted == mgr.current_retained_events


def test_p16_multiple_distinct_pairs_and_reactivation():
    mgr = RiskEventManager(EventManagerConfig(resolve_after_missed_frames=2))
    mgr.ingest([_make_raw_event(1, 2), _make_raw_event(3, 4)], frame_index=0, timestamp=0.0)
    assert mgr.total_events_created == 2
    # Resolve both
    mgr.ingest([], frame_index=2, timestamp=0.2)
    assert mgr.total_events_resolved == 2
    # Reactivate pair (1, 2) creates a new managed event
    mgr.ingest([_make_raw_event(1, 2)], frame_index=3, timestamp=0.3)
    assert mgr.total_events_created == 3
    assert mgr.active_events == 1
    assert mgr.resolved_events == 2
    metrics = mgr.get_lifecycle_metrics()
    assert metrics["current_retained_events"] == 3
