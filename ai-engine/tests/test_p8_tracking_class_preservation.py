import numpy as np

from app.detection.combined_detector import COMBINED_CLASSES
from app.pipeline.traffic_pipeline import TrafficAnalyticsPipeline
from app.tracking.bytetrack_tracker import ByteTrackTracker
from app.tracking.tracking_models import TrackingConfig


def test_bytetrack_preserves_all_8_canonical_class_names():
    tracker = ByteTrackTracker(config=TrackingConfig(target_classes=COMBINED_CLASSES))
    detections = [
        {
            "bbox": [10.0 + cid * 60.0, 20.0, 50.0 + cid * 60.0, 120.0],
            "confidence": 0.9,
            "class_id": cid,
            "class_name": cname,
        }
        for cid, cname in COMBINED_CLASSES.items()
    ]
    tracks = tracker.update(detections=detections, frame_index=0, timestamp=0.0)
    assert len(tracks) == len(COMBINED_CLASSES)
    by_id = {t.class_id: t.class_name for t in tracks}
    assert by_id == COMBINED_CLASSES


def test_pipeline_invokes_detector_once_per_frame():
    class CountingDetector:
        def __init__(self):
            self.calls = 0

        def detect(self, frame):
            self.calls += 1
            return [
                {
                    "bbox": [100.0, 100.0, 160.0, 260.0],
                    "confidence": 0.85,
                    "class_id": 7,
                    "class_name": "pedestrian",
                }
            ]

    det = CountingDetector()
    pipeline = TrafficAnalyticsPipeline(detector=det)
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    for i in range(5):
        res = pipeline.process_frame(frame, frame_index=i, timestamp=i * 0.1)
        assert res.tracks[0].class_name == "pedestrian"
    assert det.calls == 5
