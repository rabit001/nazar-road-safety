import numpy as np
from app.detection.object_detector import ObjectDetector

def test_model_loads_and_runs_inference():
    detector = ObjectDetector()

    image = np.zeros((640, 640, 3), dtype=np.uint8)

    results = detector.model.predict(
        source=image,
        conf=0.4,
        classes=[0, 1, 2, 3, 5],
        verbose=False
    )

    assert len(results) == 1
    assert results[0].boxes is not None