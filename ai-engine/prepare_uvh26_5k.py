"""Prepare a controlled 5,000-image UVH-26 training dataset with class-aware selection."""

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
TRAIN_COCO_JSON = RAW_BASE / "UVH-26-Train" / "UVH-26-MV-Train.json"
PILOT_MANIFEST = RAW_BASE / "pilot_manifest.json"
TEST_MANIFEST = Path(r"D:\NAZAR-DATA\processed\uvh26_test\test_manifest.json")

PILOT_TRAIN_IMAGES = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot\images\train")
PILOT_VAL_IMAGES = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot\images\val")
FULL_TRAIN_IMAGES = Path(r"D:\NAZAR-DATA\processed\uvh26_full\images\train")

OUTPUT_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_5k")
REPO_ID = "iisc-aim/UVH-26"
TARGET_TOTAL = 5000
SEED = 42


def select_5k_images(
    all_images: list[dict],
    annotations_by_image: dict[int, list[dict]],
    pilot_train_ids: set[int],
    excluded_names: set[str],
) -> list[dict]:
    rng = random.Random(SEED)
    pilot_images = [img for img in all_images if img["id"] in pilot_train_ids]
    if len(pilot_images) != 1200:
        raise RuntimeError(f"Expected 1200 pilot train images, found {len(pilot_images)}")

    candidates = [
        img for img in all_images
        if img["id"] not in pilot_train_ids and img["file_name"] not in excluded_names
    ]
    needed = TARGET_TOTAL - len(pilot_images)
    if len(candidates) < needed:
        raise RuntimeError(f"Not enough candidates: {len(candidates)} < {needed}")

    # Compute class frequency across candidates for inverse-frequency weighting
    class_img_freq = Counter()
    img_classes: dict[int, set[int]] = {}
    for img in candidates:
        cids = {CATEGORY_MAP[a["category_id"]] for a in annotations_by_image.get(img["id"], [])}
        img_classes[img["id"]] = cids
        for c in cids:
            class_img_freq[c] += 1

    # Prioritize rare classes (bicycle=5, bus=1, truck=2, other_vehicle=6)
    rare_classes = {5, 1, 2, 6}
    rare_candidates = [img for img in candidates if img_classes[img["id"]] & rare_classes]
    weights = [
        sum(1.0 / max(1, class_img_freq[c]) for c in (img_classes[img["id"]] & rare_classes))
        for img in rare_candidates
    ]

    selected_extra: list[dict] = []
    selected_ids: set[int] = set()
    rare_target = min(1800, len(rare_candidates), needed)

    # Weighted sampling without replacement for rare-class enrichment
    pool = list(zip(rare_candidates, weights))
    while len(selected_extra) < rare_target and pool:
        total_w = sum(w for _, w in pool)
        r = rng.uniform(0, total_w)
        upto = 0.0
        for idx, (img, w) in enumerate(pool):
            upto += w
            if upto >= r:
                selected_extra.append(img)
                selected_ids.add(img["id"])
                pool.pop(idx)
                break

    remaining_pool = [img for img in candidates if img["id"] not in selected_ids]
    remaining_needed = needed - len(selected_extra)
    selected_extra.extend(rng.sample(remaining_pool, remaining_needed))

    combined = pilot_images + selected_extra
    if len({img["id"] for img in combined}) != TARGET_TOTAL:
        raise RuntimeError("Duplicate image IDs in 5K selection!")
    if len({img["file_name"] for img in combined}) != TARGET_TOTAL:
        raise RuntimeError("Duplicate filenames in 5K selection!")
    return combined


def main() -> None:
    with open(PILOT_MANIFEST, "r", encoding="utf-8") as f:
        pilot_manifest = json.load(f)
    pilot_train_ids = {img["id"] for img in pilot_manifest["splits"]["train"]["images"]}
    pilot_val_names = {img["file_name"] for img in pilot_manifest["splits"]["val"]["images"]}

    with open(TEST_MANIFEST, "r", encoding="utf-8") as f:
        test_manifest = json.load(f)
    test_names = {img["file_name"] for img in test_manifest["images"]}
    excluded_names = pilot_val_names | test_names

    print("Loading UVH-26-MV-Train.json...")
    with open(TRAIN_COCO_JSON, "r", encoding="utf-8") as f:
        coco = json.load(f)

    annotations_by_image: dict[int, list[dict]] = {}
    for ann in coco["annotations"]:
        annotations_by_image.setdefault(ann["image_id"], []).append(ann)

    selected_images = select_5k_images(coco["images"], annotations_by_image, pilot_train_ids, excluded_names)
    print(f"Selected {len(selected_images)} unique training images.")

    print("Indexing Hugging Face repository...")
    api = HfApi()
    repo_files = api.list_repo_tree(REPO_ID, repo_type="dataset", recursive=True)
    path_index = {
        Path(item.path).name: item.path
        for item in repo_files
        if item.path.lower().endswith(".png") and item.path.startswith("UVH-26-Train/")
    }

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
            for candidate_dir in (FULL_TRAIN_IMAGES, PILOT_TRAIN_IMAGES):
                cand = candidate_dir / filename
                if cand.exists():
                    shutil.copy2(cand, image_path)
                    img = cv2.imread(str(image_path))
                    if img is not None and img.shape[1] == image["width"] and img.shape[0] == image["height"]:
                        reused = True
                        break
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
            return ("dim_error", filename, reused, 0, Counter())

        label_lines = []
        local_invalid = 0
        local_counts = Counter()

        for ann in annotations_by_image.get(image_id, []):
            cid = ann["category_id"]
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

    total_obj_counts = Counter()
    total_img_counts = Counter()
    reused_count = 0
    downloaded_count = 0
    invalid_boxes = 0

    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = [executor.submit(process_image, img) for img in selected_images]
        for idx, future in enumerate(as_completed(futures), start=1):
            status, name, reused, local_invalid, local_counts = future.result()
            if status != "ok":
                raise RuntimeError(f"Failed on {name}: {status}")
            if reused:
                reused_count += 1
            else:
                downloaded_count += 1
            invalid_boxes += local_invalid
            total_obj_counts.update(local_counts)
            for cid, cnt in local_counts.items():
                if cnt > 0:
                    total_img_counts[cid] += 1
            if idx % 250 == 0 or idx == len(selected_images):
                print(
                    f"Progress: {idx}/{len(selected_images)} | Reused: {reused_count} | Downloaded: {downloaded_count}",
                    flush=True,
                )

    if invalid_boxes > 0:
        raise RuntimeError(f"Found {invalid_boxes} invalid boxes")

    manifest_out = {
        "dataset": "UVH-26-5K-Train",
        "seed": SEED,
        "count": len(selected_images),
        "images": selected_images,
    }
    (OUTPUT_DIR / "train_manifest.json").write_text(json.dumps(manifest_out, indent=2), encoding="utf-8")

    yaml_content = (
        f"path: {OUTPUT_DIR.as_posix()}\n"
        f"train: images/train\n"
        f"val: {PILOT_VAL_IMAGES.as_posix()}\n\n"
        f"names:\n"
    )
    for cid, cname in enumerate(CLASS_NAMES):
        yaml_content += f"  {cid}: {cname}\n"
    (OUTPUT_DIR / "dataset.yaml").write_text(yaml_content, encoding="utf-8")

    audit = {
        "selected_images": len(selected_images),
        "reused_images": reused_count,
        "newly_downloaded_images": downloaded_count,
        "total_annotations": sum(total_obj_counts.values()),
        "invalid_boxes": invalid_boxes,
        "val_overlap": len({img["file_name"] for img in selected_images} & pilot_val_names),
        "test_overlap": len({img["file_name"] for img in selected_images} & test_names),
        "per_class_objects": {CLASS_NAMES[cid]: total_obj_counts[cid] for cid in range(len(CLASS_NAMES))},
        "per_class_images": {CLASS_NAMES[cid]: total_img_counts[cid] for cid in range(len(CLASS_NAMES))},
    }
    (OUTPUT_DIR / "dataset_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print("\n5K DATASET AUDIT:")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
