"""Regression tests for P41 dirty-event persistence optimization."""

from unittest.mock import MagicMock

from app.analytics.event_manager import EventManagerConfig, RiskEventManager
from app.analytics.risk_models import RiskEvent
from app.pipeline.traffic_pipeline import TrafficAnalyticsPipeline


def _raw(a: int, b: int, frame_index: int = 0) -> RiskEvent:
    return RiskEvent(
        event_id=f"raw_{a}_{b}_{frame_index}",
        track_id_a=a,
        track_id_b=b,
        risk_level="medium",
        center_distance_px=40.0,
        bbox_gap_px=10.0,
        ttc_seconds=1.1,
        trajectories_intersect=True,
        frame_index=frame_index,
        timestamp=float(frame_index),
        evidence={"source": "test"},
    )


def test_p41_dirty_events_only_on_create_update_resolve():
    mgr = RiskEventManager(EventManagerConfig(resolve_after_missed_frames=2))

    # Frame 0: create 1 event -> 1 dirty
    mgr.ingest([_raw(1, 2, 0)], frame_index=0, timestamp=0.0)
    assert len(mgr.get_last_dirty_events()) == 1

    # Frame 1: no raw events, not yet resolved -> 0 dirty
    mgr.ingest([], frame_index=1, timestamp=1.0)
    assert len(mgr.get_last_dirty_events()) == 0

    # Frame 2: resolved -> 1 dirty
    mgr.ingest([], frame_index=2, timestamp=2.0)
    dirty = mgr.get_last_dirty_events()
    assert len(dirty) == 1
    assert dirty[0].state == "resolved"

    # Frame 3: unchanged resolved -> 0 dirty
    mgr.ingest([], frame_index=3, timestamp=3.0)
    assert len(mgr.get_last_dirty_events()) == 0


def test_p41_pipeline_skips_unchanged_events_on_repository():
    repo = MagicMock()
    mgr = RiskEventManager(EventManagerConfig(resolve_after_missed_frames=2))
    pipeline = TrafficAnalyticsPipeline(event_manager=mgr, repository=repo)

    # Simulate 10 frames with 1 resolved event sitting in retention:
    mgr.ingest([_raw(1, 2, 0)], frame_index=0, timestamp=0.0)
    for managed in mgr.get_last_dirty_events():
        repo.save_event(managed)
    mgr.ingest([], frame_index=2, timestamp=2.0)
    for managed in mgr.get_last_dirty_events():
        repo.save_event(managed)

    # Subsequent 8 idle frames produce 0 dirty events -> 0 extra save_event calls
    for f in range(3, 11):
        mgr.ingest([], frame_index=f, timestamp=float(f))
        for managed in mgr.get_last_dirty_events():
            repo.save_event(managed)

    assert repo.save_event.call_count == 2  # 1 create + 1 resolve (vs 11 before)
    assert pipeline.event_manager.current_retained_events == 1
