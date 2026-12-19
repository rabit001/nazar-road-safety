import json
import random
from pathlib import Path
from collections import defaultdict

BASE = Path(r"D:\NAZAR-DATA\raw\uvh26")
OUTPUT = BASE / "pilot_manifest.json"

SEED = 42
TRAIN_TARGET = 1200
VAL_TARGET = 300

SPLITS = {
    "train": BASE / "UVH-26-Train" / "UVH-26-MV-Train.json",
    "val": BASE / "UVH-26-Val" / "UVH-26-MV-Val.json",
}

random.seed(SEED)

manifest = {
    "dataset": "UVH-26",
    "annotation_version": "Majority Voting",
    "seed": SEED,
    "splits": {}
}

for split, annotation_path in SPLITS.items():
    print("\nProcessing:", split)

    with open(annotation_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    images = data["images"]
    annotations = data["annotations"]

    image_by_id = {image["id"]: image for image in images}

    image_categories = defaultdict(set)

    for ann in annotations:
        image_categories[ann["image_id"]].add(ann["category_id"])

    category_images = defaultdict(list)

    for image_id, categories in image_categories.items():
        for category_id in categories:
            category_images[category_id].append(image_id)

    target = TRAIN_TARGET if split == "train" else VAL_TARGET

    selected = set()

    # First, guarantee representation of every source category
    # wherever possible.
    for category_id in sorted(category_images):
        candidates = category_images[category_id][:]
        random.shuffle(candidates)

        if len(selected) < target and candidates:
            selected.add(candidates[0])

    # Fill the remaining quota with a reproducible random sample.
    remaining = [
        image["id"]
        for image in images
        if image["id"] not in selected
    ]

    random.shuffle(remaining)

    needed = max(0, target - len(selected))
    selected.update(remaining[:needed])

    selected_images = [
        image_by_id[image_id]
        for image_id in sorted(selected)
    ]

    selected_annotations = [
        ann for ann in annotations
        if ann["image_id"] in selected
    ]

    distribution = defaultdict(int)

    for ann in selected_annotations:
        distribution[ann["category_id"]] += 1

    manifest["splits"][split] = {
        "images": selected_images,
        "annotations": selected_annotations,
        "image_count": len(selected_images),
        "annotation_count": len(selected_annotations),
        "class_distribution": dict(distribution),
    }

    print("Selected images:", len(selected_images))
    print("Selected annotations:", len(selected_annotations))
    print("Class distribution:")

    for category in data["categories"]:
        category_id = category["id"]
        print(
            category["name"],
            ":",
            distribution[category_id]
        )

with open(OUTPUT, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

print("\nManifest saved:", OUTPUT)
print("Pilot manifest generation completed.")
