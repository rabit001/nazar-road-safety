"""Isolated baseline evaluation of pretrained YOLOv8s on UVH-26 pilot val set."""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
import ultralytics
from ultralytics import YOLO

VAL_IMAGES_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot\images\val")
VAL_LABELS_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot\labels\val")
OUTPUT_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot\baseline_results")
VISUALS_DIR = OUTPUT_DIR / "visuals"
MODEL_PATH = Path(r"C:\Users\rabit.mansuri\NAZAR\ai-engine\yolov8s.pt")

NAZAR_CLASSES = {
    0: "car",
    1: "bus",
    2: "truck",
    3: "three_wheeler",
    4: "two_wheeler",
    5: "bicycle",
    6: "other_vehicle",
}

# COCO class IDs -> NAZAR 7-class IDs.
# Note: three_wheeler (3) and other_vehicle (6) have no COCO equivalent.
COCO_TO_NAZAR = {
    1: 5,  # bicycle -> bicycle
    2: 0,  # car -> car
    3: 4,  # motorcycle -> two_wheeler
    5: 1,  # bus -> bus
    7: 2,  # truck -> truck
}

CONF_THRESHOLD = 0.25
NMS_IOU_THRESHOLD = 0.45
EVAL_IOU_THRESHOLD = 0.50
IMGSZ = 1280


def load_ground_truth(label_path: Path, img_w: int, img_h: int) -> list[dict]:
    boxes = []
    if not label_path.exists():
        return boxes
    content = label_path.read_text(encoding="utf-8").strip()
    if not content:
        return boxes
    for line in content.splitlines():
        cid_s, cx_s, cy_s, bw_s, bh_s = line.split()
        cid = int(cid_s)
        cx, cy, bw, bh = float(cx_s), float(cy_s), float(bw_s), float(bh_s)
        x1 = (cx - bw / 2) * img_w
        y1 = (cy - bh / 2) * img_h
        x2 = (cx + bw / 2) * img_w
        y2 = (cy + bh / 2) * img_h
        boxes.append({"class_id": cid, "bbox": [x1, y1, x2, y2]})
    return boxes


def compute_iou(box_a: list[float], box_b: list[float]) -> float:
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
    area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def compute_ap(recalls: np.ndarray, precisions: np.ndarray) -> float:
    mrec = np.concatenate(([0.0], recalls, [1.0]))
    mpre = np.concatenate(([1.0], precisions, [0.0]))
    for i in range(mpre.size - 1, 0, -1):
        mpre[i - 1] = np.maximum(mpre[i - 1], mpre[i])
    i = np.where(mrec[1:] != mrec[:-1])[0]
    return float(np.sum((mrec[i + 1] - mrec[i]) * mpre[i + 1]))


def evaluate_ap_for_class(
    gt_by_img: dict[str, list[list[float]]],
    preds_for_class: list[tuple[str, float, list[float]]],
    iou_thresh: float,
) -> float:
    total_gt = sum(len(v) for v in gt_by_img.values())
    if total_gt == 0 or not preds_for_class:
        return 0.0

    preds_sorted = sorted(preds_for_class, key=lambda x: x[1], reverse=True)
    matched = {img: np.zeros(len(boxes), dtype=bool) for img, boxes in gt_by_img.items()}

    tp = np.zeros(len(preds_sorted))
    fp = np.zeros(len(preds_sorted))

    for idx, (img_name, _conf, pbox) in enumerate(preds_sorted):
        gt_boxes = gt_by_img.get(img_name, [])
        best_iou = 0.0
        best_gt_idx = -1
        for gt_idx, gbox in enumerate(gt_boxes):
            iou = compute_iou(pbox, gbox)
            if iou > best_iou:
                best_iou = iou
                best_gt_idx = gt_idx
        if best_iou >= iou_thresh and best_gt_idx >= 0 and not matched[img_name][best_gt_idx]:
            tp[idx] = 1.0
            matched[img_name][best_gt_idx] = True
        else:
            fp[idx] = 1.0

    tp_cum = np.cumsum(tp)
    fp_cum = np.cumsum(fp)
    recalls = tp_cum / total_gt
    precisions = tp_cum / np.maximum(tp_cum + fp_cum, 1e-9)
    return compute_ap(recalls, precisions)


def draw_comparison(
    img_path: Path,
    gts: list[dict],
    preds: list[dict],
    out_path: Path,
) -> None:
    img = cv2.imread(str(img_path))
    if img is None:
        return

    for gt in gts:
        x1, y1, x2, y2 = [int(v) for v in gt["bbox"]]
        cv2.rectangle(img, (x1, y1), (x2, y2), (0, 200, 0), 2)
        cv2.putText(
            img,
            f"GT:{NAZAR_CLASSES[gt['class_id']]}",
            (x1, max(15, y1 - 5)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 200, 0),
            2,
        )

    for pred in preds:
        x1, y1, x2, y2 = [int(v) for v in pred["bbox"]]
        cv2.rectangle(img, (x1, y1), (x2, y2), (0, 0, 255), 2)
        cv2.putText(
            img,
            f"P:{NAZAR_CLASSES[pred['class_id']]} {pred['confidence']:.2f}",
            (x1, min(img.shape[0] - 5, y2 + 15)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 0, 255),
            2,
        )

    cv2.imwrite(str(out_path), img)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    VISUALS_DIR.mkdir(parents=True, exist_ok=True)

    model = YOLO(str(MODEL_PATH))
    val_images = sorted(VAL_IMAGES_DIR.glob("*.png"))
    if len(val_images) != 300:
        raise RuntimeError(f"Expected 300 val images, found {len(val_images)}")

    # Confusion matrix: rows = GT (0..6, 7=background/FP), cols = Pred (0..6, 7=background/FN)
    cm = np.zeros((8, 8), dtype=int)

    tp_per_class = Counter()
    fp_per_class = Counter()
    fn_per_class = Counter()

    gt_by_class_img: dict[int, dict[str, list[list[float]]]] = {c: defaultdict(list) for c in NAZAR_CLASSES}
    preds_by_class: dict[int, list[tuple[str, float, list[float]]]] = {c: [] for c in NAZAR_CLASSES}

    sample_indices = {0, 50, 100, 150, 200, 250}

    for idx, img_path in enumerate(val_images):
        img = cv2.imread(str(img_path))
        if img is None:
            raise RuntimeError(f"Cannot read {img_path}")
        h, w = img.shape[:2]

        gts = load_ground_truth(VAL_LABELS_DIR / f"{img_path.stem}.txt", w, h)
        for gt in gts:
            gt_by_class_img[gt["class_id"]][img_path.name].append(gt["bbox"])

        results = model.predict(
            source=str(img_path),
            conf=CONF_THRESHOLD,
            iou=NMS_IOU_THRESHOLD,
            imgsz=IMGSZ,
            classes=list(COCO_TO_NAZAR.keys()),
            verbose=False,
        )

        preds = []
        for res in results:
            for box in res.boxes:
                coco_id = int(box.cls[0])
                if coco_id not in COCO_TO_NAZAR:
                    continue
                nazar_id = COCO_TO_NAZAR[coco_id]
                conf = float(box.conf[0])
                bbox = [float(v) for v in box.xyxy[0].tolist()]
                preds.append({"class_id": nazar_id, "confidence": conf, "bbox": bbox})
                preds_by_class[nazar_id].append((img_path.name, conf, bbox))

        if idx in sample_indices:
            draw_comparison(img_path, gts, preds, VISUALS_DIR / f"compare_{img_path.name}")

        # Match predictions to GT for P/R/F1 and confusion matrix
        preds_sorted = sorted(preds, key=lambda x: x["confidence"], reverse=True)
        gt_matched = [False] * len(gts)

        for pred in preds_sorted:
            best_iou = 0.0
            best_gt_idx = -1
            for gt_idx, gt in enumerate(gts):
                if gt_matched[gt_idx]:
                    continue
                iou = compute_iou(pred["bbox"], gt["bbox"])
                if iou > best_iou:
                    best_iou = iou
                    best_gt_idx = gt_idx

            if best_iou >= EVAL_IOU_THRESHOLD and best_gt_idx >= 0:
                gt_matched[best_gt_idx] = True
                gt_cid = gts[best_gt_idx]["class_id"]
                pred_cid = pred["class_id"]
                cm[gt_cid, pred_cid] += 1
                if gt_cid == pred_cid:
                    tp_per_class[pred_cid] += 1
                else:
                    fp_per_class[pred_cid] += 1
                    fn_per_class[gt_cid] += 1
            else:
                cm[7, pred["class_id"]] += 1
                fp_per_class[pred["class_id"]] += 1

        for gt_idx, gt in enumerate(gts):
            if not gt_matched[gt_idx]:
                cm[gt["class_id"], 7] += 1
                fn_per_class[gt["class_id"]] += 1

    # Compute per-class metrics and mAP
    iou_thresholds = np.linspace(0.50, 0.95, 10)
    per_class_metrics = {}
    ap50_list = []
    ap50_95_list = []

    for cid, cname in NAZAR_CLASSES.items():
        tp = tp_per_class[cid]
        fp = fp_per_class[cid]
        fn = fn_per_class[cid]
        gt_count = sum(len(v) for v in gt_by_class_img[cid].values())
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

        aps = [evaluate_ap_for_class(gt_by_class_img[cid], preds_by_class[cid], float(t)) for t in iou_thresholds]
        ap50 = aps[0]
        ap50_95 = float(np.mean(aps))
        ap50_list.append(ap50)
        ap50_95_list.append(ap50_95)

        per_class_metrics[cname] = {
            "class_id": cid,
            "coco_supported": cid not in (3, 6),
            "gt_count": gt_count,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "ap50": round(ap50, 4),
            "ap50_95": round(ap50_95, 4),
        }

    total_tp = sum(tp_per_class.values())
    total_fp = sum(fp_per_class.values())
    total_fn = sum(fn_per_class.values())
    overall_precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
    overall_recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
    overall_f1 = (
        2 * overall_precision * overall_recall / (overall_precision + overall_recall)
        if (overall_precision + overall_recall) > 0
        else 0.0
    )

    summary = {
        "model": str(MODEL_PATH.name),
        "ultralytics_version": ultralytics.__version__,
        "val_images": len(val_images),
        "conf_threshold": CONF_THRESHOLD,
        "nms_iou_threshold": NMS_IOU_THRESHOLD,
        "eval_iou_threshold": EVAL_IOU_THRESHOLD,
        "imgsz": IMGSZ,
        "overall": {
            "tp": total_tp,
            "fp": total_fp,
            "fn": total_fn,
            "precision": round(overall_precision, 4),
            "recall": round(overall_recall, 4),
            "f1": round(overall_f1, 4),
            "mAP50_all7": round(float(np.mean(ap50_list)), 4),
            "mAP50_95_all7": round(float(np.mean(ap50_95_list)), 4),
            "mAP50_supported5": round(float(np.mean([ap50_list[i] for i in (0, 1, 2, 4, 5)])), 4),
            "mAP50_95_supported5": round(float(np.mean([ap50_95_list[i] for i in (0, 1, 2, 4, 5)])), 4),
        },
        "per_class": per_class_metrics,
    }

    (OUTPUT_DIR / "baseline_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    labels_with_bg = [NAZAR_CLASSES[i] for i in range(7)] + ["background"]
    with open(OUTPUT_DIR / "confusion_matrix.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["GT \\ Pred"] + labels_with_bg)
        for r_idx, r_name in enumerate(labels_with_bg):
            writer.writerow([r_name] + cm[r_idx].tolist())

    print(json.dumps(summary, indent=2))
    print("\nConfusion Matrix saved to:", OUTPUT_DIR / "confusion_matrix.csv")


if __name__ == "__main__":
    main()
