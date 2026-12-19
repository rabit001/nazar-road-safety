"""CPU-only dataset audit script for NAZAR M10.1 pedestrian detection.

Inspects YOLO-format dataset splits for:
- Missing images or missing annotation files
- Invalid or out-of-bounds bounding boxes
- Empty label files
- Class distribution
- Train/val/test filename leakage
"""

from collections import Counter
import json
from pathlib import Path
import sys

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp"}


def audit_split(split_dir: Path) -> dict:
    images_dir = split_dir / "images"
    labels_dir = split_dir / "labels"

    image_stems = {
        p.stem: p for p in images_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    } if images_dir.is_dir() else {}
    label_stems = {
        p.stem: p for p in labels_dir.iterdir()
        if p.is_file() and p.suffix.lower() == ".txt"
    } if labels_dir.is_dir() else {}

    missing_labels = sorted(set(image_stems) - set(label_stems))
    missing_images = sorted(set(label_stems) - set(image_stems))
    empty_labels = []
    invalid_boxes = []
    out_of_bounds = []
    class_counts: Counter[str] = Counter()

    for stem, lbl_path in label_stems.items():
        lines = [ln.strip() for ln in lbl_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if not lines:
            empty_labels.append(stem)
            continue
        for line_no, line in enumerate(lines, start=1):
            parts = line.split()
            if len(parts) != 5:
                invalid_boxes.append(f"{stem}:{line_no}")
                continue
            try:
                cls_id = parts[0]
                cx, cy, w, h = (float(v) for v in parts[1:])
            except ValueError:
                invalid_boxes.append(f"{stem}:{line_no}")
                continue

            if w <= 0 or h <= 0:
                invalid_boxes.append(f"{stem}:{line_no}")
                continue
            if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0 and 0.0 < w <= 1.0 and 0.0 < h <= 1.0):
                out_of_bounds.append(f"{stem}:{line_no}")
            class_counts[cls_id] += 1

    return {
        "image_count": len(image_stems),
        "label_count": len(label_stems),
        "missing_labels": len(missing_labels),
        "missing_images": len(missing_images),
        "empty_labels": len(empty_labels),
        "invalid_boxes": len(invalid_boxes),
        "out_of_bounds_boxes": len(out_of_bounds),
        "class_distribution": dict(class_counts),
        "stems": set(image_stems),
    }


def audit_dataset(dataset_root: Path) -> dict:
    splits = {}
    stems_by_split = {}
    for split in ("train", "val", "test"):
        split_path = dataset_root / split
        if split_path.is_dir():
            res = audit_split(split_path)
            stems_by_split[split] = res.pop("stems")
            splits[split] = res

    leakage = {}
    split_names = list(stems_by_split.keys())
    for i in range(len(split_names)):
        for j in range(i + 1, len(split_names)):
            a, b = split_names[i], split_names[j]
            overlap = stems_by_split[a] & stems_by_split[b]
            leakage[f"{a}_vs_{b}"] = len(overlap)

    return {"dataset_root": str(dataset_root), "splits": splits, "leakage": leakage}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python audit_pedestrian_dataset.py <dataset_root>")
        sys.exit(1)
    report = audit_dataset(Path(sys.argv[1]))
    print(json.dumps(report, indent=2))
