"""Prepare an independent 500-image UVH-26 test set with zero overlap with pilot_manifest.json."""

from __future__ import annotations

import json
import random
import shutil
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import cv2
from huggingface_hub import HfApi, hf_hub_download

from prepare_uvh26_pilot import CATEGORY_MAP, CLASS_NAMES

RAW_BASE = Path(r"D:\NAZAR-DATA\raw\uvh26")
PILOT_MANIFEST = RAW_BASE / "pilot_manifest.json"
VAL_COCO_JSON = RAW_BASE / "UVH-26-Val" / "UVH-26-MV-Val.json"
OUTPUT_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_test")
REPO_ID = "iisc-aim/UVH-26"
SAMPLE_SIZE = 500
SEED = 42


def main() -> None:
    with open(PILOT_MANIFEST, "r", encoding="utf-8") as f:
        pilot_manifest = json.load(f)

    pilot_val_names = {img["file_name"] for img in pilot_manifest["splits"]["val"]["images"]}
    pilot_train_names = {img["file_name"] for img in pilot_manifest["splits"]["train"]["images"]}
    excluded_names = pilot_val_names | pilot_train_names

    with open(VAL_COCO_JSON, "r", encoding="utf-8") as f:
        val_coco = json.load(f)

    remaining_images = [
        img for img in val_coco["images"]
        if img["file_name"] not in excluded_names
    ]
    if len(remaining_images) < SAMPLE_SIZE:
        raise RuntimeError(f"Only {len(remaining_images)} remaining val images, need {SAMPLE_SIZE}")

    rng = random.Random(SEED)
    selected_images = rng.sample(remaining_images, SAMPLE_SIZE)
    selected_ids = {img["id"] for img in selected_images}

    selected_names = {img["file_name"] for img in selected_images}
    assert not (selected_names & pilot_val_names), "Overlap with pilot val detected!"
    assert not (selected_names & pilot_train_names), "Overlap with pilot train detected!"

    annotations_by_image: dict[int, list[dict]] = {}
    for ann in val_coco["annotations"]:
        if ann["image_id"] in selected_ids:
            annotations_by_image.setdefault(ann["image_id"], []).append(ann)

    print("Indexing Hugging Face repository...")
    api = HfApi()
    repo_files = api.list_repo_tree(REPO_ID, repo_type="dataset", recursive=True)
    path_index = {
        Path(item.path).name: item.path
        for item in repo_files
        if item.path.lower().endswith(".png") and item.path.startswith("UVH-26-Val/")
    }

    image_dir = OUTPUT_DIR / "images"
    label_dir = OUTPUT_DIR / "labels"
    image_dir.mkdir(parents=True, exist_ok=True)
    label_dir.mkdir(parents=True, exist_ok=True)

    def process_image(image: dict):
        filename = image["file_name"]
        image_id = image["id"]
        repo_path = path_index.get(filename)
        if repo_path is None:
            return ("missing", filename, 0, Counter())

        image_path = image_dir / filename
        img = None
        if image_path.exists():
            img = cv2.imread(str(image_path))
            if img is None or img.shape[1] != image["width"] or img.shape[0] != image["height"]:
                img = None
                image_path.unlink(missing_ok=True)

        if img is None:
            local_path = hf_hub_download(
                repo_id=REPO_ID,
                filename=repo_path,
                repo_type="dataset",
                local_dir=str(RAW_BASE),
            )
            shutil.copy2(local_path, image_path)
            img = cv2.imread(str(image_path))

        if img is None:
            raise RuntimeError(f"Cannot read image: {image_path}")

        height, width = img.shape[:2]
        if width != image["width"] or height != image["height"]:
            return ("dim_error", filename, 0, Counter())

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
        return ("ok", filename, local_invalid, local_counts)

    total_counts = Counter()
    invalid_boxes = 0
    downloaded = 0

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(process_image, img) for img in selected_images]
        for idx, future in enumerate(as_completed(futures), start=1):
            status, name, local_invalid, local_counts = future.result()
            if status != "ok":
                raise RuntimeError(f"Failed on {name}: {status}")
            invalid_boxes += local_invalid
            total_counts.update(local_counts)
            downloaded += 1
            if idx % 50 == 0 or idx == len(selected_images):
                print(f"Progress: {idx}/{len(selected_images)} | Downloaded: {downloaded}", flush=True)

    if invalid_boxes > 0:
        raise RuntimeError(f"Found {invalid_boxes} invalid boxes")

    manifest_out = {
        "dataset": "UVH-26-Test-Independent",
        "seed": SEED,
        "count": len(selected_images),
        "images": selected_images,
    }
    (OUTPUT_DIR / "test_manifest.json").write_text(json.dumps(manifest_out, indent=2), encoding="utf-8")

    yaml_content = f"path: {OUTPUT_DIR.as_posix()}\ntest: images\n\nnames:\n"
    for cid, cname in enumerate(CLASS_NAMES):
        yaml_content += f"  {cid}: {cname}\n"
    (OUTPUT_DIR / "dataset.yaml").write_text(yaml_content, encoding="utf-8")

    print(f"\nINDEPENDENT TEST SET READY: {downloaded} images, {sum(total_counts.values())} annotations")
    for cid, cname in enumerate(CLASS_NAMES):
        print(f"  {cid} ({cname}): {total_counts[cid]}")


if __name__ == "__main__":
    main()
