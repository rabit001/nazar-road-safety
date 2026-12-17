import json
import cv2
from pathlib import Path

from app.detection.object_detector import ObjectDetector
from app.evaluation.evaluator import calculate_iou

IMAGE_PATH = Path("data/test/traffic.jpg")
ANNOTATION_PATH = Path("annotations/traffic.json")
OUTPUT_PATH = Path("data/processed/evaluation_comparison.jpg")

CONFIDENCE = 0.25
IOU_THRESHOLD = 0.50

def match_detections(ground_truth, predictions):
    candidates = []

    for pred_index, prediction in enumerate(predictions):
        for gt_index, gt in enumerate(ground_truth):
            if prediction["class_name"] != gt["class_name"]:
                continue

            iou = calculate_iou(
                prediction["bbox"],
                gt["bbox"]
            )

            if iou >= IOU_THRESHOLD:
                candidates.append((iou, pred_index, gt_index))

    candidates.sort(reverse=True)

    matched_predictions = set()
    matched_ground_truth = set()

    for iou, pred_index, gt_index in candidates:
        if pred_index in matched_predictions:
            continue

        if gt_index in matched_ground_truth:
            continue

        matched_predictions.add(pred_index)
        matched_ground_truth.add(gt_index)

    return matched_ground_truth, matched_predictions

def draw_box(image, bbox, color, label):
    x1, y1, x2, y2 = map(int, bbox)

    cv2.rectangle(
        image,
        (x1, y1),
        (x2, y2),
        color,
        3
    )

    text_y = max(y1 - 8, 20)

    cv2.putText(
        image,
        label,
        (x1, text_y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        color,
        2
    )

def main():
    image = cv2.imread(str(IMAGE_PATH))

    if image is None:
        raise FileNotFoundError(IMAGE_PATH)

    data = json.loads(
        ANNOTATION_PATH.read_text(encoding="utf-8")
    )

    ground_truth = data["annotations"]

    detector = ObjectDetector()

    predictions = detector.detect(
        str(IMAGE_PATH),
        confidence=CONFIDENCE
    )

    matched_gt, matched_predictions = match_detections(
        ground_truth,
        predictions
    )

    gt_image = image.copy()
    pred_image = image.copy()

    # Ground truth panel
    for index, item in enumerate(ground_truth):
        color = (
            (0, 255, 0)
            if index in matched_gt
            else (0, 255, 255)
        )

        status = (
            "MATCHED"
            if index in matched_gt
            else "MISSED"
        )

        draw_box(
            gt_image,
            item["bbox"],
            color,
            f'{item["class_name"]} {status}'
        )

    # Prediction panel
    for index, item in enumerate(predictions):
        color = (
            (255, 0, 0)
            if index in matched_predictions
            else (0, 0, 255)
        )

        status = (
            "MATCHED"
            if index in matched_predictions
            else "FALSE POSITIVE"
        )

        draw_box(
            pred_image,
            item["bbox"],
            color,
            f'{item["class_name"]} {item["confidence"]:.2f} {status}'
        )

    # Resize both panels to a manageable display size
    target_width = 1200
    scale = target_width / image.shape[1]
    target_height = int(image.shape[0] * scale)

    gt_image = cv2.resize(
        gt_image,
        (target_width, target_height)
    )

    pred_image = cv2.resize(
        pred_image,
        (target_width, target_height)
    )

    cv2.putText(
        gt_image,
        "GROUND TRUTH",
        (20, 45),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.2,
        (0, 255, 0),
        3
    )

    cv2.putText(
        pred_image,
        "YOLO PREDICTIONS",
        (20, 45),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.2,
        (255, 0, 0),
        3
    )

    comparison = cv2.hconcat([
        gt_image,
        pred_image
    ])

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    cv2.imwrite(
        str(OUTPUT_PATH),
        comparison
    )

    print("\nNAZAR VISUAL EVALUATION")
    print("=======================")
    print(f"Ground truth: {len(ground_truth)}")
    print(f"Predictions: {len(predictions)}")
    print(f"Matched: {len(matched_gt)}")
    print(f"Missed: {len(ground_truth) - len(matched_gt)}")
    print(
        f"False positives: "
        f"{len(predictions) - len(matched_predictions)}"
    )
    print(f"Saved: {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
