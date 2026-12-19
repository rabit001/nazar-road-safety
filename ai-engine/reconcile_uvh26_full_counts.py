"""Reconcile annotation counts across COCO JSON, train_manifest.json, YOLO labels, and dataset_audit.json."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from prepare_uvh26_pilot import CATEGORY_MAP, CLASS_NAMES

RAW_COCO = Path(r"D:\NAZAR-DATA\raw\uvh26\UVH-26-Train\UVH-26-MV-Train.json")
FULL_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_full")
LBL_DIR = FULL_DIR / "labels" / "train"
AUDIT_JSON = FULL_DIR / "dataset_audit.json"


def main() -> None:
    with open(RAW_COCO, "r", encoding="utf-8") as f:
        coco = json.load(f)

    coco_counts = Counter()
    coco_by_img = Counter()
    for ann in coco["annotations"]:
        cid = CATEGORY_MAP[ann["category_id"]]
        coco_counts[cid] += 1
        coco_by_img[ann["image_id"]] += 1

    yolo_counts = Counter()
    diffs = []
    for image in coco["images"]:
        lbl_path = LBL_DIR / f"{Path(image['file_name']).stem}.txt"
        lines = [l for l in lbl_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        for l in lines:
            yolo_counts[int(l.split()[0])] += 1
        if len(lines) != coco_by_img[image["id"]]:
            diffs.append((image["file_name"], coco_by_img[image["id"]], len(lines)))

    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))

    print("Source Totals:")
    print(f"  1. Original COCO JSON: {sum(coco_counts.values())}")
    print(f"  2. dataset_audit.json: {audit['annotations']}")
    print(f"  3. Current YOLO labels: {sum(yolo_counts.values())}")
    print("\nPer-class comparison (COCO vs YOLO vs dataset_audit.json):")
    for cid, cname in enumerate(CLASS_NAMES):
        print(
            f"  {cid} ({cname}): COCO={coco_counts[cid]}, "
            f"YOLO={yolo_counts[cid]}, "
            f"Audit={audit['class_distribution'][cname]}, "
            f"Diff(COCO-YOLO)={coco_counts[cid] - yolo_counts[cid]}"
        )
    print(f"\nImages with count mismatch ({len(diffs)}):")
    for fname, c_cnt, y_cnt in diffs[:20]:
        print(f"  {fname}: COCO={c_cnt}, YOLO={y_cnt}, diff={c_cnt - y_cnt}")


if __name__ == "__main__":
    main()
