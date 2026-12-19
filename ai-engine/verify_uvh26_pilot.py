"""Verify the prepared UVH-26 pilot YOLO dataset and generate visual inspection samples."""

from __future__ import annotations

import random
from collections import Counter
from pathlib import Path

import cv2
import yaml

DATASET_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot")
INSPECTION_DIR = DATASET_DIR / "_visual_inspection"

EXPECTED_COUNTS = {
    "train": 1200,
    "val": 300,
}

EXPECTED_CLASSES = {
    0: "car",
    1: "bus",
    2: "truck",
    3: "three_wheeler",
    4: "two_wheeler",
    5: "bicycle",
    6: "other_vehicle",
}


def verify_dataset_yaml() -> None:
    yaml_path = DATASET_DIR / "dataset.yaml"
    if not yaml_path.exists():
        raise FileNotFoundError(f"Missing dataset.yaml: {yaml_path}")

    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if Path(data.get("path", "")) != DATASET_DIR:
        raise ValueError(f"dataset.yaml path mismatch: {data.get('path')} != {DATASET_DIR}")
    if data.get("train") != "images/train":
        raise ValueError(f"dataset.yaml train mismatch: {data.get('train')}")
    if data.get("val") != "images/val":
        raise ValueError(f"dataset.yaml val mismatch: {data.get('val')}")

    names = data.get("names", {})
    normalized_names = {int(k): v for k, v in names.items()}
    if normalized_names != EXPECTED_CLASSES:
        raise ValueError(f"dataset.yaml names mismatch: {normalized_names} != {EXPECTED_CLASSES}")

    print("dataset.yaml verified successfully.")


def verify_split(split: str, expected_count: int) -> tuple[int, Counter]:
    image_dir = DATASET_DIR / "images" / split
    label_dir = DATASET_DIR / "labels" / split

    images = sorted(image_dir.glob("*.png"))
    labels = sorted(label_dir.glob("*.txt"))

    if len(images) != expected_count:
        raise RuntimeError(f"{split}: expected {expected_count} images, found {len(images)}")
    if len(labels) != expected_count:
        raise RuntimeError(f"{split}: expected {expected_count} labels, found {len(labels)}")

    image_stems = {p.stem for p in images}
    label_stems = {p.stem for p in labels}
    if image_stems != label_stems:
        missing_labels = image_stems - label_stems
        extra_labels = label_stems - image_stems
        raise RuntimeError(
            f"{split}: stem mismatch (missing labels: {len(missing_labels)}, extra labels: {len(extra_labels)})"
        )

    class_counts: Counter = Counter()
    total_boxes = 0

    for label_path in labels:
        content = label_path.read_text(encoding="utf-8").strip()
        if not content:
            continue
        for line_no, line in enumerate(content.splitlines(), start=1):
            parts = line.split()
            if len(parts) != 5:
                raise ValueError(f"{label_path}:{line_no} expected 5 fields, got {len(parts)}")

            class_id = int(parts[0])
            if class_id not in EXPECTED_CLASSES:
                raise ValueError(f"{label_path}:{line_no} invalid class_id {class_id}")

            cx, cy, w, h = (float(v) for v in parts[1:])
            if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0 and 0.0 < w <= 1.0 and 0.0 < h <= 1.0):
                raise ValueError(f"{label_path}:{line_no} out-of-range YOLO coords: {(cx, cy, w, h)}")

            class_counts[class_id] += 1
            total_boxes += 1

    print(f"\nSplit '{split}' verified: {len(images)} images, {total_boxes} annotations.")
    for cid, cname in EXPECTED_CLASSES.items():
        print(f"  {cid} ({cname}): {class_counts[cid]}")

    return total_boxes, class_counts


def generate_visual_inspection(samples_per_split: int = 3) -> list[Path]:
    INSPECTION_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)
    saved: list[Path] = []

    for split in ("train", "val"):
        image_dir = DATASET_DIR / "images" / split
        label_dir = DATASET_DIR / "labels" / split
        images = sorted(image_dir.glob("*.png"))
        chosen = rng.sample(images, min(samples_per_split, len(images)))

        for img_path in chosen:
            img = cv2.imread(str(img_path))
            if img is None:
                raise RuntimeError(f"Failed to read image for visual inspection: {img_path}")
            h, w = img.shape[:2]

            label_path = label_dir / f"{img_path.stem}.txt"
            content = label_path.read_text(encoding="utf-8").strip()
            if content:
                for line in content.splitlines():
                    cid_str, cx_s, cy_s, bw_s, bh_s = line.split()
                    cid = int(cid_str)
                    cx, cy, bw, bh = float(cx_s), float(cy_s), float(bw_s), float(bh_s)
                    x1 = int((cx - bw / 2) * w)
                    y1 = int((cy - bh / 2) * h)
                    x2 = int((cx + bw / 2) * w)
                    y2 = int((cy + bh / 2) * h)
                    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(
                        img,
                        EXPECTED_CLASSES[cid],
                        (x1, max(15, y1 - 5)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 255, 0),
                        2,
                    )

            out_path = INSPECTION_DIR / f"{split}_{img_path.name}"
            cv2.imwrite(str(out_path), img)
            saved.append(out_path)

    print(f"\nGenerated {len(saved)} visual inspection images in {INSPECTION_DIR}")
    return saved


def main() -> None:
    verify_dataset_yaml()
    total_boxes = 0
    total_counts: Counter = Counter()

    for split, expected_count in EXPECTED_COUNTS.items():
        boxes, counts = verify_split(split, expected_count)
        total_boxes += boxes
        total_counts.update(counts)

    # Verify no train/val filename overlap
    train_names = {p.name for p in (DATASET_DIR / "images" / "train").glob("*.png")}
    val_names = {p.name for p in (DATASET_DIR / "images" / "val").glob("*.png")}
    overlap = train_names & val_names
    if overlap:
        raise RuntimeError(f"Train/val overlap detected: {len(overlap)} images")

    print(f"\nTotal annotations across train+val: {total_boxes}")
    for cid, cname in EXPECTED_CLASSES.items():
        print(f"  {cid} ({cname}): {total_counts[cid]}")

    generate_visual_inspection(samples_per_split=3)
    print("\nALL VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
