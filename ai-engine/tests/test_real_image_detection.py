
import cv2
from pathlib import Path

from app.detection.object_detector import ObjectDetector


def test_real_traffic_image_detection():
    image_path = Path("data/test/traffic.jpg")

    assert image_path.exists(), "Traffic test image is missing"

    detector = ObjectDetector()
    detections = detector.detect(str(image_path), confidence=0.25)

    image = cv2.imread(str(image_path))
    assert image is not None

    height, width = image.shape[:2]

    for detection in detections:
        assert detection["class_name"] in {
            "person",
            "bicycle",
            "car",
            "motorcycle",
            "bus",
            "truck",
            "other_vehicle"
        }

        assert 0 <= detection["confidence"] <= 1
        assert len(detection["bbox"]) == 4

        x1, y1, x2, y2 = detection["bbox"]

        assert 0 <= x1 < x2 <= width
        assert 0 <= y1 < y2 <= height

    print(f"\nDetected objects: {len(detections)}")

    for detection in detections:
        print(detection)
