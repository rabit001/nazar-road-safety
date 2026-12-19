"""Prepare the full 21,349-image UVH-26 training dataset in YOLO format."""

from __future__ import annotations

import json
import os
import shutil
import time

os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "30")
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import cv2
from huggingface_hub import HfApi, hf_hub_download

from prepare_uvh26_pilot import CATEGORY_MAP, CLASS_NAMES

RAW_BASE = Path(r"D:\NAZAR-DATA\raw\uvh26")
TRAIN_COCO_JSON = RAW_BASE / "UVH-26-Train" / "UVH-26-MV-Train.json"
PILOT_MANIFEST = RAW_BASE / "pilot_manifest.json"
TEST_MANIFEST = Path(r"D:\NAZAR-DATA\processed\uvh26_test\test_manifest.json")
PILOT_VAL_IMAGES = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot\images\val")
FIVE_K_TRAIN_IMAGES = Path(r"D:\NAZAR-DATA\processed\uvh26_5k\images\train")
PILOT_TRAIN_IMAGES = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot\images\train")
OUTPUT_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_full")
REPO_ID = "iisc-aim/UVH-26"


def main() -> None:
    if not TRAIN_COCO_JSON.exists():
        raise FileNotFoundError(f"Missing COCO JSON: {TRAIN_COCO_JSON}")
    if not PILOT_VAL_IMAGES.exists():
        raise FileNotFoundError(f"Missing pilot val images: {PILOT_VAL_IMAGES}")

    print("Loading UVH-26-MV-Train.json...")
    with open(TRAIN_COCO_JSON, "r", encoding="utf-8") as f:
        coco = json.load(f)

    images = coco["images"]
    annotations = coco["annotations"]
    print(f"Found {len(images)} images and {len(annotations)} annotations.")

    annotations_by_image: dict[int, list[dict]] = {}
    for ann in annotations:
        annotations_by_image.setdefault(ann["image_id"], []).append(ann)

    print("Indexing Hugging Face repository...")
    api = HfApi()
    repo_files = api.list_repo_tree(REPO_ID, repo_type="dataset", recursive=True)
    path_index = {
        Path(item.path).name: item.path
        for item in repo_files
        if item.path.lower().endswith(".png") and item.path.startswith("UVH-26-Train/")
    }
    print(f"Indexed {len(path_index)} UVH-26-Train images.")

    image_dir = OUTPUT_DIR / "images" / "train"
    label_dir = OUTPUT_DIR / "labels" / "train"
    image_dir.mkdir(parents=True, exist_ok=True)
    label_dir.mkdir(parents=True, exist_ok=True)

    def process_image(image: dict):
        filename = image["file_name"]
        image_id = image["id"]
        repo_path = path_index.get(filename)
        if repo_path is None:
            return ("missing", filename, False, 0, Counter())

        image_path = image_dir / filename
        reused = False
        img = None
        if image_path.exists():
            img = cv2.imread(str(image_path))
            if img is not None and img.shape[1] == image["width"] and img.shape[0] == image["height"]:
                reused = True
            else:
                img = None
                image_path.unlink(missing_ok=True)

        if img is None:
            for cand_dir in (FIVE_K_TRAIN_IMAGES, PILOT_TRAIN_IMAGES):
                cand = cand_dir / filename
                if cand.exists():
                    shutil.copy2(cand, image_path)
                    img = cv2.imread(str(image_path))
                    if img is not None and img.shape[1] == image["width"] and img.shape[0] == image["height"]:
                        reused = True
                        break
                    img = None
                    image_path.unlink(missing_ok=True)

        if img is None:
            raw_candidate = RAW_BASE / repo_path
            if raw_candidate.exists():
                shutil.copy2(raw_candidate, image_path)
                img = cv2.imread(str(image_path))
                if img is not None and img.shape[1] == image["width"] and img.shape[0] == image["height"]:
                    reused = True
                else:
                    img = None
                    image_path.unlink(missing_ok=True)

        if img is None:
            last_err = None
            for attempt in range(3):
                try:
                    local_path = hf_hub_download(
                        repo_id=REPO_ID,
                        filename=repo_path,
                        repo_type="dataset",
                        local_dir=str(RAW_BASE),
                    )
                    shutil.copy2(local_path, image_path)
                    img = cv2.imread(str(image_path))
                    if img is not None:
                        break
                except Exception as exc:
                    last_err = exc
                    time.sleep(2 ** attempt)
            if img is None and last_err is not None:
                raise RuntimeError(f"Download failed for {filename}: {last_err}")

        if img is None:
            raise RuntimeError(f"Cannot read image: {image_path}")

        height, width = img.shape[:2]
        if width != image["width"] or height != image["height"]:
            return ("dim_error", filename, reused, 0, Counter())

        label_lines = []
        local_invalid = 0
        local_counts = Counter()

        for ann in annotations_by_image.get(image_id, []):
            cid = ann["category_id"]
            if cid not in CATEGORY_MAP:
                raise ValueError(f"Unknown category ID: {cid}")
            class_id = CATEGORY_MAP[cid]
            x, y, bw, bh = ann["bbox"]

            if bw <= 0 or bh <= 0 or x < 0 or y < 0 or x + bw > width or y + bh > height:
                local_invalid += 1
                continue

            cx = (x + bw / 2) / width
            cy = (y + bh / 2) / height
            nw = bw / width
            nh = bh / height
            if not (0 <= cx <= 1 and 0 <= cy <= 1 and 0 < nw <= 1 and 0 < nh <= 1):
                local_invalid += 1
                continue

            label_lines.append(f"{class_id} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}")
            local_counts[class_id] += 1

        label_path = label_dir / f"{Path(filename).stem}.txt"
        label_path.write_text("\n".join(label_lines), encoding="utf-8")
        return ("ok", filename, reused, local_invalid, local_counts)

    total_counts = Counter()
    invalid_boxes = 0
    processed = 0
    reused_count = 0
    downloaded_count = 0

    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = [executor.submit(process_image, img) for img in images]
        for idx, future in enumerate(as_completed(futures), start=1):
            status, name, reused, local_invalid, local_counts = future.result()
            if status != "ok":
                raise RuntimeError(f"Failed on {name}: {status}")
            if reused:
                reused_count += 1
            else:
                downloaded_count += 1
            invalid_boxes += local_invalid
            total_counts.update(local_counts)
            processed += 1
            if idx % 500 == 0 or idx == len(images):
                print(
                    f"Progress: {idx}/{len(images)} | Reused: {reused_count} | Downloaded: {downloaded_count}",
                    flush=True,
                )

    if invalid_boxes > 0:
        raise RuntimeError(f"Found {invalid_boxes} invalid boxes")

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
        "images": processed,
        "reused_images": reused_count,
        "newly_downloaded_images": downloaded_count,
        "annotations": sum(total_counts.values()),
        "invalid_boxes": invalid_boxes,
        "val_overlap": val_overlap,
        "test_overlap": test_overlap,
        "class_distribution": {CLASS_NAMES[cid]: total_counts[cid] for cid in range(len(CLASS_NAMES))},
    }
    (OUTPUT_DIR / "dataset_audit.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\nFULL DATASET PREPARATION COMPLETE:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
