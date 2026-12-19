import json
from collections import Counter
from pathlib import Path

base = Path(r"D:\NAZAR-DATA\raw\uvh26")

files = {
    "train": base / "UVH-26-Train" / "UVH-26-MV-Train.json",
    "val": base / "UVH-26-Val" / "UVH-26-MV-Val.json",
}

reference_categories = None

for split, path in files.items():
    print("\n" + "=" * 65)
    print(f"{split.upper()} DATASET AUDIT")
    print("=" * 65)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    categories = {
        c["id"]: c["name"]
        for c in data["categories"]
    }

    if reference_categories is None:
        reference_categories = categories
    else:
        print("Category IDs consistent:", categories == reference_categories)

    image_map = {
        image["id"]: image
        for image in data["images"]
    }

    counts = Counter()
    invalid_boxes = 0
    out_of_bounds = 0
    missing_image_refs = 0
    invalid_dimensions = 0

    for ann in data["annotations"]:
        category_id = ann["category_id"]
        counts[category_id] += 1

        image = image_map.get(ann["image_id"])

        if image is None:
            missing_image_refs += 1
            continue

        x, y, w, h = ann["bbox"]
        width = image["width"]
        height = image["height"]

        if w <= 0 or h <= 0:
            invalid_boxes += 1
            continue

        if x < 0 or y < 0 or x + w > width or y + h > height:
            out_of_bounds += 1

        if width <= 0 or height <= 0:
            invalid_dimensions += 1

    annotated_ids = {
        ann["image_id"] for ann in data["annotations"]
    }

    unannotated_images = len(image_map) - len(annotated_ids)

    print("Images:", len(data["images"]))
    print("Annotations:", len(data["annotations"]))
    print("Unannotated images:", unannotated_images)
    print("Invalid boxes:", invalid_boxes)
    print("Out-of-bounds boxes:", out_of_bounds)
    print("Missing image references:", missing_image_refs)
    print("Invalid image dimensions:", invalid_dimensions)

    print("\nClass distribution:")
    for category_id, name in categories.items():
        print(f"{category_id:2} | {name:18} | {counts[category_id]:8}")

print("\nAudit completed.")
