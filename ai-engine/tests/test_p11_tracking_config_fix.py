import numpy as np

from app.detection.combined_detector import COMBINED_CLASSES
from app.detection.vehicle_detector import VEHICLE_CLASSES
from app.pipeline.traffic_pipeline import TrafficAnalyticsPipeline
from app.tracking.bytetrack_tracker import ByteTrackTracker
from app.tracking.tracking_models import TrackingConfig


def test_combined_pipeline_tracks_two_wheeler_and_other_vehicle():
    class CombinedDetector:
        def detect(self, frame):
            return [
                {"bbox": [200.0, 300.0, 240.0, 420.0], "confidence": 0.9, "class_id": 7, "class_name": "pedestrian"},
                {"bbox": [250.0, 300.0, 310.0, 420.0], "confidence": 0.9, "class_id": 4, "class_name": "two_wheeler"},
                {"bbox": [400.0, 300.0, 500.0, 420.0], "confidence": 0.9, "class_id": 6, "class_name": "other_vehicle"},
            ]

    pipe = TrafficAnalyticsPipeline(detector=CombinedDetector())
    assert pipe.tracker.config.target_classes == COMBINED_CLASSES
    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    res = pipe.process_frame(frame, frame_index=0, timestamp=0.0)
    tracked = {t.class_id: t.class_name for t in res.tracks}
    assert tracked == {7: "pedestrian", 4: "two_wheeler", 6: "other_vehicle"}


def test_coco_pipeline_keeps_default_coco_classes():
    class DummyCocoDetector:
        def detect(self, frame):
            return []

    pipe = TrafficAnalyticsPipeline(detector=DummyCocoDetector())
    assert pipe.tracker.config.target_classes == TrackingConfig().target_classes
