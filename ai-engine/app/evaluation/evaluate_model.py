import json
from pathlib import Path

from app.detection.object_detector import ObjectDetector
from app.evaluation.evaluator import evaluate_detections

ANNOTATION_PATH = Path("annotations/traffic.json")
OUTPUT_PATH = Path("data/processed/evaluation_report.json")
IMAGE_PATH = Path("data/test/traffic.jpg")

CONFIDENCE = 0.25
IOU_THRESHOLD = 0.50

def main():
    if not ANNOTATION_PATH.exists():
        raise FileNotFoundError(
            f"Annotation file missing: {ANNOTATION_PATH}"
        )

    if not IMAGE_PATH.exists():
        raise FileNotFoundError(
            f"Test image missing: {IMAGE_PATH}"
        )

    data = json.loads(
        ANNOTATION_PATH.read_text(encoding="utf-8")
    )

    ground_truth = data["annotations"]

    print("Loading NAZAR YOLO detector...")
    detector = ObjectDetector()

    print("Running object detection...")
    predictions = detector.detect(
        str(IMAGE_PATH),
        confidence=CONFIDENCE
    )

    report = evaluate_detections(
        ground_truth,
        predictions,
        iou_threshold=IOU_THRESHOLD
    )

    report["image"] = IMAGE_PATH.as_posix()
    report["confidence_threshold"] = CONFIDENCE
    report["ground_truth_total"] = len(ground_truth)
    report["prediction_total"] = len(predictions)

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_PATH.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nNAZAR EVALUATION REPORT")
    print("=======================")

    print(f"Ground truth: {len(ground_truth)}")
    print(f"Predictions: {len(predictions)}")
    print(f"IoU threshold: {IOU_THRESHOLD}")

    overall = report["overall"]

    print("\nOVERALL RESULTS")
    print("----------------")

    for key, value in overall.items():
        if isinstance(value, float):
            print(f"{key}: {value:.4f}")
        else:
            print(f"{key}: {value}")

    print("\nCLASS-WISE RESULTS")
    print("------------------")

    for class_name, metrics in report["classes"].items():
        print(f"\n{class_name}")

        for key, value in metrics.items():
            if isinstance(value, float):
                print(f"  {key}: {value:.4f}")
            else:
                print(f"  {key}: {value}")

    print(f"\nReport saved: {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
