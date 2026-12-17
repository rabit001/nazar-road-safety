from pathlib import Path
from app.detection.object_detector import ObjectDetector
from app.detection.visualizer import draw_detections

def main():
    image_path = "data/test/traffic.jpg"
    output_path = "data/processed/traffic_detected.jpg"

    detector = ObjectDetector()

    detections = detector.detect(
    image_path,
    confidence=0.25
)

    result = draw_detections(
        image_path,
        detections,
        output_path
    )

    print("\nNAZAR Detection Report")
    print("======================")
    print(f"Total objects detected: {len(detections)}")

    for detection in detections:
        print(
            f'{detection["class_name"]}: '
            f'{detection["confidence"]:.2%}'
        )

    print(f"\nAnnotated image saved: {result}")


if __name__ == "__main__":
    main()
