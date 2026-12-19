"""Evaluate the fine-tuned YOLOv8s best.pt checkpoint using the exact baseline methodology."""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
import ultralytics
from ultralytics import YOLO

from evaluate_uvh26_baseline import (
    CONF_THRESHOLD,
    EVAL_IOU_THRESHOLD,
    IMGSZ,
    NAZAR_CLASSES,
    NMS_IOU_THRESHOLD,
    VAL_IMAGES_DIR,
    VAL_LABELS_DIR,
    compute_iou,
    draw_comparison,
    evaluate_ap_for_class,
    load_ground_truth,
)

MODEL_PATH = Path(r"D:\NAZAR-DATA\runs\uvh26_pilot\yolov8s_960_e50\weights\best.pt")
OUTPUT_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot\trained_results")
VISUALS_DIR = OUTPUT_DIR / "visuals"


def main() -> None:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Trained checkpoint not found: {MODEL_PATH}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    VISUALS_DIR.mkdir(parents=True, exist_ok=True)

    model = YOLO(str(MODEL_PATH))
    val_images = sorted(VAL_IMAGES_DIR.glob("*.png"))
    if len(val_images) != 300:
        raise RuntimeError(f"Expected 300 val images, found {len(val_images)}")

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
            verbose=False,
        )

        preds = []
        for res in results:
            for box in res.boxes:
                nazar_id = int(box.cls[0])
                if nazar_id not in NAZAR_CLASSES:
                    continue
                conf = float(box.conf[0])
                bbox = [float(v) for v in box.xyxy[0].tolist()]
                preds.append({"class_id": nazar_id, "confidence": conf, "bbox": bbox})
                preds_by_class[nazar_id].append((img_path.name, conf, bbox))

        if idx in sample_indices:
            draw_comparison(img_path, gts, preds, VISUALS_DIR / f"compare_{img_path.name}")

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
        "model": str(MODEL_PATH),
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
        },
        "per_class": per_class_metrics,
    }

    (OUTPUT_DIR / "trained_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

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
