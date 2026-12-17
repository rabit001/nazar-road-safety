import json
from pathlib import Path

from app.detection.object_detector import ObjectDetector
from app.evaluation.error_analyzer import analyze_detection_errors

ANNOTATION_PATH = Path("annotations/traffic.json")
IMAGE_PATH = Path("data/test/traffic.jpg")
OUTPUT_PATH = Path("data/processed/detection_error_analysis.json")

CONFIDENCE = 0.25
IOU_THRESHOLD = 0.50

def main():
    if not ANNOTATION_PATH.exists():
        raise FileNotFoundError(ANNOTATION_PATH)

    if not IMAGE_PATH.exists():
        raise FileNotFoundError(IMAGE_PATH)

    annotation_data = json.loads(
        ANNOTATION_PATH.read_text(encoding="utf-8")
    )

    ground_truth = annotation_data["annotations"]

    print("Loading NAZAR detector...")
    detector = ObjectDetector()

    print("Generating predictions...")
    predictions = detector.detect(
        str(IMAGE_PATH),
        confidence=CONFIDENCE
    )

    analysis = analyze_detection_errors(
        ground_truth,
        predictions,
        iou_threshold=IOU_THRESHOLD
    )

    analysis["image"] = IMAGE_PATH.as_posix()
    analysis["confidence_threshold"] = CONFIDENCE
    analysis["ground_truth_total"] = len(ground_truth)
    analysis["prediction_total"] = len(predictions)

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_PATH.write_text(
        json.dumps(analysis, indent=4),
        encoding="utf-8"
    )

    print("\nNAZAR DETECTION ERROR ANALYSIS")
    print("==============================")
    print(f"Ground truth: {len(ground_truth)}")
    print(f"Predictions: {len(predictions)}")

    print("\nERROR SUMMARY")
    print("-------------")

    for name, count in analysis["summary"].items():
        print(f"{name}: {count}")

    print("\nCLASSIFICATION MISMATCHES")
    print("-------------------------")

    for item in analysis["classification_mismatches"]:
        print(
            f'GT: {item["ground_truth_class"]} | '
            f'Predicted: {item["predicted_class"]} | '
            f'IoU: {item["iou"]:.4f}'
        )

    print("\nMISSED OBJECTS")
    print("--------------")

    for item in analysis["missed_ground_truth"]:
        print(
            f'GT: {item["ground_truth_class"]} | '
            f'Best overlap: {item["best_overlap_class"]} | '
            f'IoU: {item["best_overlap_iou"]:.4f} | '
            f'Reason: {item["reason"]}'
        )

    print("\nUNMATCHED PREDICTIONS")
    print("---------------------")

    for item in analysis["unmatched_predictions"]:
        print(
            f'Prediction: {item["predicted_class"]} | '
            f'Best overlap: {item["best_overlap_class"]} | '
            f'IoU: {item["best_overlap_iou"]:.4f} | '
            f'Reason: {item["reason"]}'
        )

    print(f"\nFull report saved: {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
