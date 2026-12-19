"""Final data-integrity audit of D:\\NAZAR-DATA\\processed\\uvh26_full before training."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
from PIL import Image

from prepare_uvh26_pilot import CLASS_NAMES

RAW_COCO = Path(r"D:\NAZAR-DATA\raw\uvh26\UVH-26-Train\UVH-26-MV-Train.json")
FULL_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_full")
IMG_DIR = FULL_DIR / "images" / "train"
LBL_DIR = FULL_DIR / "labels" / "train"
AUDIT_VIS_DIR = FULL_DIR / "_audit_visuals"


def main() -> None:
    AUDIT_VIS_DIR.mkdir(parents=True, exist_ok=True)

    with open(RAW_COCO, "r", encoding="utf-8") as f:
        coco = json.load(f)

    images = coco["images"]
    img_by_id = {img["id"]: img for img in images}
    anns_by_img: dict[int, list[dict]] = {}
    for ann in coco["annotations"]:
        anns_by_img.setdefault(ann["image_id"], []).append(ann)

    dim_mismatches = []
    skipped_boxes = []
    missing_files = 0
    malformed_labels = 0
    invalid_cids = 0
    invalid_coords = 0
    total_checked_boxes = 0

    for image in images:
        fname = image["file_name"]
        img_path = IMG_DIR / fname
        lbl_path = LBL_DIR / f"{Path(fname).stem}.txt"

        if not img_path.exists() or not lbl_path.exists():
            missing_files += 1
            continue

        with Image.open(img_path) as im:
            actual_w, actual_h = im.size

        if actual_w != image["width"] or actual_h != image["height"]:
            dim_mismatches.append((image, actual_w, actual_h))

        # Check skipped source boxes
        for ann in anns_by_img.get(image["id"], []):
            x, y, bw, bh = ann["bbox"]
            if bw <= 0 or bh <= 0 or x < 0 or y < 0 or x + bw > actual_w or y + bh > actual_h:
                skipped_boxes.append({
                    "image_id": image["id"],
                    "file_name": fname,
                    "actual_size": (actual_w, actual_h),
                    "coco_size": (image["width"], image["height"]),
                    "category_id": ann["category_id"],
                    "bbox": ann["bbox"],
                })

        # Check YOLO label file
        content = lbl_path.read_text(encoding="utf-8").strip()
        if content:
            for line in content.splitlines():
                parts = line.split()
                if len(parts) != 5:
                    malformed_labels += 1
                    continue
                cid = int(parts[0])
                if cid < 0 or cid > 6:
                    invalid_cids += 1
                cx, cy, nw, nh = (float(v) for v in parts[1:])
                if not (0.0 <= cx <= 1.0 and 0.0 <= cy <= 1.0 and 0.0 < nw <= 1.0 and 0.0 < nh <= 1.0):
                    invalid_coords += 1
                total_checked_boxes += 1

    # Generate visual overlays for the 5 dimension-mismatched images
    for image, aw, ah in dim_mismatches:
        fname = image["file_name"]
        img = cv2.imread(str(IMG_DIR / fname))
        lbl_path = LBL_DIR / f"{Path(fname).stem}.txt"
        content = lbl_path.read_text(encoding="utf-8").strip()
        if content:
            for line in content.splitlines():
                cid_s, cx_s, cy_s, bw_s, bh_s = line.split()
                cid = int(cid_s)
                cx, cy, bw, bh = float(cx_s), float(cy_s), float(bw_s), float(bh_s)
                x1 = int((cx - bw / 2) * aw)
                y1 = int((cy - bh / 2) * ah)
                x2 = int((cx + bw / 2) * aw)
                y2 = int((cy + bh / 2) * ah)
                cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(img, CLASS_NAMES[cid], (x1, max(15, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        cv2.imwrite(str(AUDIT_VIS_DIR / f"dim_mismatch_{fname}"), img)

    print(f"Total images checked: {len(images)}")
    print(f"Missing files: {missing_files}")
    print(f"Malformed labels: {malformed_labels}")
    print(f"Invalid class IDs: {invalid_cids}")
    print(f"Invalid normalized coords: {invalid_coords}")
    print(f"Total valid YOLO boxes checked: {total_checked_boxes}")
    print(f"\nDimension mismatches ({len(dim_mismatches)}):")
    for image, aw, ah in dim_mismatches:
        print(f"  {image['file_name']}: COCO=({image['width']}x{image['height']}), Actual=({aw}x{ah})")
    print(f"\nSkipped invalid source boxes ({len(skipped_boxes)}):")
    for sb in skipped_boxes:
        print(f"  {sb}")


if __name__ == "__main__":
    main()
