"""Fast verification and completion of the full 21,349-image UVH-26 training dataset."""

from __future__ import annotations

import json
import os
import shutil
import time
from collections import Counter
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download
from PIL import Image

from prepare_uvh26_pilot import CATEGORY_MAP, CLASS_NAMES

os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "30")

RAW_BASE = Path(r"D:\NAZAR-DATA\raw\uvh26")
TRAIN_COCO_JSON = RAW_BASE / "UVH-26-Train" / "UVH-26-MV-Train.json"
PILOT_MANIFEST = RAW_BASE / "pilot_manifest.json"
TEST_MANIFEST = Path(r"D:\NAZAR-DATA\processed\uvh26_test\test_manifest.json")
PILOT_VAL_IMAGES = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot\images\val")
OUTPUT_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_full")
REPO_ID = "iisc-aim/UVH-26"


def main() -> None:
    print("Loading UVH-26-MV-Train.json...", flush=True)
    with open(TRAIN_COCO_JSON, "r", encoding="utf-8") as f:
        coco = json.load(f)

    images = coco["images"]
    annotations = coco["annotations"]
    if len({img["id"] for img in images}) != len(images):
        raise RuntimeError("Duplicate image IDs in source COCO JSON!")

    annotations_by_image: dict[int, list[dict]] = {}
    for ann in annotations:
        annotations_by_image.setdefault(ann["image_id"], []).append(ann)

    image_dir = OUTPUT_DIR / "images" / "train"
    label_dir = OUTPUT_DIR / "labels" / "train"
    image_dir.mkdir(parents=True, exist_ok=True)
    label_dir.mkdir(parents=True, exist_ok=True)

    path_index = None
    total_counts = Counter()
    invalid_boxes = 0
    reused_count = 0
    downloaded_count = 0
    dim_mismatches = []

    for idx, image in enumerate(images, start=1):
        filename = image["file_name"]
        image_id = image["id"]
        image_path = image_dir / filename

        valid = False
        w, h = image["width"], image["height"]
        if image_path.exists():
            try:
                with Image.open(image_path) as im:
                    w, h = im.size
                valid = True
                reused_count += 1
                if w != image["width"] or h != image["height"]:
                    dim_mismatches.append((filename, (image["width"], image["height"]), (w, h)))
            except Exception:
                valid = False

        if not valid:
            if path_index is None:
                api = HfApi()
                repo_files = api.list_repo_tree(REPO_ID, repo_type="dataset", recursive=True)
                path_index = {
                    Path(item.path).name: item.path
                    for item in repo_files
                    if item.path.lower().endswith(".png") and item.path.startswith("UVH-26-Train/")
                }
            repo_path = path_index[filename]
            for attempt in range(3):
                try:
                    local_path = hf_hub_download(
                        repo_id=REPO_ID,
                        filename=repo_path,
                        repo_type="dataset",
                        local_dir=str(RAW_BASE),
                        force_download=True,
                    )
                    shutil.copy2(local_path, image_path)
                    with Image.open(image_path) as im:
                        w, h = im.size
                    if w == image["width"] and h == image["height"]:
                        valid = True
                        downloaded_count += 1
                        break
                except Exception:
                    time.sleep(2 ** attempt)
            if not valid:
                raise RuntimeError(f"Failed to verify/download {filename}")

        width, height = w, h
        label_lines = []
        for ann in annotations_by_image.get(image_id, []):
            class_id = CATEGORY_MAP[ann["category_id"]]
            x, y, bw, bh = ann["bbox"]
            if bw <= 0 or bh <= 0 or x < 0 or y < 0 or x + bw > width or y + bh > height:
                invalid_boxes += 1
                continue
            cx = (x + bw / 2) / width
            cy = (y + bh / 2) / height
            nw = bw / width
            nh = bh / height
            if not (0 <= cx <= 1 and 0 <= cy <= 1 and 0 < nw <= 1 and 0 < nh <= 1):
                invalid_boxes += 1
                continue
            label_lines.append(f"{class_id} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}")
            total_counts[class_id] += 1

        label_path = label_dir / f"{Path(filename).stem}.txt"
        if not label_path.exists():
            label_path.write_text("\n".join(label_lines), encoding="utf-8")

        if idx % 5000 == 0 or idx == len(images):
            print(f"Verified: {idx}/{len(images)} | Reused: {reused_count} | Downloaded: {downloaded_count}", flush=True)

    if invalid_boxes > 0:
        print(f"Note: skipped {invalid_boxes} invalid source boxes.", flush=True)

    with open(PILOT_MANIFEST, "r", encoding="utf-8") as f:
        pilot_val_names = {img["file_name"] for img in json.load(f)["splits"]["val"]["images"]}
    with open(TEST_MANIFEST, "r", encoding="utf-8") as f:
        test_names = {img["file_name"] for img in json.load(f)["images"]}

    train_names = {img["file_name"] for img in images}
    val_overlap = len(train_names & pilot_val_names)
    test_overlap = len(train_names & test_names)
    if val_overlap or test_overlap:
        raise RuntimeError(f"Overlap detected: val={val_overlap}, test={test_overlap}")

    yaml_content = (
        f"path: {OUTPUT_DIR.as_posix()}\n"
        f"train: images/train\n"
        f"val: {PILOT_VAL_IMAGES.as_posix()}\n\n"
        f"names:\n"
    )
    for cid, cname in enumerate(CLASS_NAMES):
        yaml_content += f"  {cid}: {cname}\n"
    (OUTPUT_DIR / "dataset.yaml").write_text(yaml_content, encoding="utf-8")

    (OUTPUT_DIR / "train_manifest.json").write_text(
        json.dumps({"dataset": "UVH-26-Full-Train", "count": len(images), "images": images}, indent=2),
        encoding="utf-8",
    )

    summary = {
        "images": len(images),
        "reused_images": reused_count,
        "newly_downloaded_images": downloaded_count,
        "dim_mismatches": len(dim_mismatches),
        "annotations": sum(total_counts.values()),
        "invalid_boxes": invalid_boxes,
        "val_overlap": val_overlap,
        "test_overlap": test_overlap,
        "class_distribution": {CLASS_NAMES[cid]: total_counts[cid] for cid in range(len(CLASS_NAMES))},
    }
    (OUTPUT_DIR / "dataset_audit.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\nFULL DATASET VERIFICATION COMPLETE:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
