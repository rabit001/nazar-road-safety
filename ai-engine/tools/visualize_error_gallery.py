import csv
import json
from pathlib import Path

import cv2

BASE_DIR = Path(__file__).resolve().parents[1]
IMAGE_PATH = BASE_DIR / "data/test/traffic.jpg"
REPORT_PATH = BASE_DIR / "data/processed/detection_error_analysis.json"
OUTPUT_DIR = BASE_DIR / "data/processed/error_gallery"
CSV_PATH = OUTPUT_DIR / "error_gallery_summary.csv"

PADDING_RATIO = 0.25

def clip_bbox(bbox, width, height):
    x1, y1, x2, y2 = map(float, bbox)

    x1 = max(0, min(width - 1, int(x1)))
    y1 = max(0, min(height - 1, int(y1)))
    x2 = max(0, min(width, int(x2)))
    y2 = max(0, min(height, int(y2)))

    if x2 <= x1 or y2 <= y1:
        return None

    return x1, y1, x2, y2


def draw_box(image, bbox, label, color):
    x1, y1, x2, y2 = map(int, bbox)

    cv2.rectangle(
        image,
        (x1, y1),
        (x2, y2),
        color,
        3,
    )

    text_y = max(25, y1 - 10)

    cv2.putText(
        image,
        label,
        (x1, text_y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        color,
        2,
        cv2.LINE_AA,
    )


def create_crop(image, gt_bbox, pred_bbox=None):
    height, width = image.shape[:2]

    boxes = [gt_bbox]

    if pred_bbox is not None:
        boxes.append(pred_bbox)

    valid_boxes = []

    for bbox in boxes:
        clipped = clip_bbox(bbox, width, height)

        if clipped is not None:
            valid_boxes.append(clipped)

    if not valid_boxes:
        return None, None

    x1 = min(box[0] for box in valid_boxes)
    y1 = min(box[1] for box in valid_boxes)
    x2 = max(box[2] for box in valid_boxes)
    y2 = max(box[3] for box in valid_boxes)

    box_width = x2 - x1
    box_height = y2 - y1

    pad_x = int(box_width * PADDING_RATIO)
    pad_y = int(box_height * PADDING_RATIO)

    crop_x1 = max(0, x1 - pad_x)
    crop_y1 = max(0, y1 - pad_y)
    crop_x2 = min(width, x2 + pad_x)
    crop_y2 = min(height, y2 + pad_y)

    crop = image[crop_y1:crop_y2, crop_x1:crop_x2].copy()

    if crop.size == 0:
        return None, None

    def relative_bbox(bbox):
        bx1, by1, bx2, by2 = bbox

        return (
            bx1 - crop_x1,
            by1 - crop_y1,
            bx2 - crop_x1,
            by2 - crop_y1,
        )

    return crop, relative_bbox


def process_errors():
    if not IMAGE_PATH.exists():
        raise FileNotFoundError(f"Image not found: {IMAGE_PATH}")

    if not REPORT_PATH.exists():
        raise FileNotFoundError(f"Error report not found: {REPORT_PATH}")

    image = cv2.imread(str(IMAGE_PATH))

    if image is None:
        raise ValueError("Could not read the traffic image.")

    height, width = image.shape[:2]

    with REPORT_PATH.open("r", encoding="utf-8") as file:
        report = json.load(file)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Remove old generated crops to avoid stale gallery images.
    for old_image in OUTPUT_DIR.glob("*.jpg"):
        old_image.unlink()

    records = []
    saved_count = 0

    categories = [
        ("missed_ground_truth", report.get("missed_ground_truth", [])),
        ("classification_mismatch", report.get("classification_mismatches", [])),
        ("unmatched_prediction", report.get("unmatched_predictions", [])),
    ]

    for category, errors in categories:
        for item in errors:

            gt_bbox = item.get("ground_truth_bbox")
            pred_bbox = item.get("prediction_bbox")

            if category == "missed_ground_truth":
                pred_bbox = item.get("best_overlap_prediction_bbox")

            if category == "unmatched_prediction":
                gt_bbox = pred_bbox
                pred_bbox = None

            if gt_bbox is None:
                continue

            crop, relative_bbox = create_crop(
                image,
                gt_bbox,
                pred_bbox,
            )

            if crop is None:
                continue

            gt_relative_bbox = relative_bbox(gt_bbox)

            if category == "unmatched_prediction":
                confidence = item.get("confidence")

                label = f"Prediction: {item.get('predicted_class', 'unknown')}"

                if confidence is not None:
                    label += f" Conf: {confidence:.3f}"

                draw_box(
                    crop,
                    gt_relative_bbox,
                    label,
                    (0, 0, 255),
                )

            else:
                gt_label = item.get(
                    "ground_truth_class",
                    "unknown",
                )

                draw_box(
                    crop,
                    gt_relative_bbox,
                    f"GT: {gt_label}",
                    (0, 255, 255),
                )

                if pred_bbox is not None:
                    pred_relative_bbox = relative_bbox(pred_bbox)

                    pred_label = item.get(
                        "predicted_class",
                        item.get("best_overlap_class", "unknown"),
                    )

                    confidence = item.get(
                        "confidence",
                        item.get("best_overlap_confidence"),
                    )

                    if confidence is not None:
                        pred_label += f" Conf: {confidence:.3f}"

                    draw_box(
                        crop,
                        pred_relative_bbox,
                        f"Prediction: {pred_label}",
                        (255, 0, 0),
                    )

            index = saved_count + 1
            filename = f"{index:03d}_{category}.jpg"
            output_path = OUTPUT_DIR / filename

            if not cv2.imwrite(str(output_path), crop):
                raise RuntimeError(
                    f"Could not save crop: {output_path}"
                )

            saved_count += 1

            records.append({
                "filename": filename,
                "category": category,
                "ground_truth_class": item.get(
                    "ground_truth_class",
                    "",
                ),
                "predicted_class": item.get(
                    "predicted_class",
                    item.get("best_overlap_class", ""),
                ),
                "iou": item.get(
                    "iou",
                    item.get("best_overlap_iou", ""),
                ),
                "confidence": item.get(
                    "confidence",
                    item.get("best_overlap_confidence", ""),
                ),
                "ground_truth_index": item.get(
                    "ground_truth_index",
                    "",
                ),
                "prediction_index": item.get(
                    "prediction_index",
                    item.get("best_overlap_prediction_index", ""),
                ),
            })

    with CSV_PATH.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        fieldnames = [
            "filename",
            "category",
            "ground_truth_class",
            "predicted_class",
            "iou",
            "confidence",
            "ground_truth_index",
            "prediction_index",
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(records)

    print("\nNAZAR Error Gallery Generated")
    print("-" * 40)
    print(f"Image dimensions: {width} x {height}")
    print(f"Missed GT objects: {len(categories[0][1])}")
    print(f"Classification mismatches: {len(categories[1][1])}")
    print(f"Unmatched predictions: {len(categories[2][1])}")
    print(f"Crops saved: {saved_count}")
    print(f"Gallery: {OUTPUT_DIR}")
    print(f"CSV report: {CSV_PATH}")


if __name__ == "__main__":
    process_errors()
