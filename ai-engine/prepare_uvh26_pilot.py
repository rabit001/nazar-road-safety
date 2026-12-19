import json
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
import cv2
from pathlib import Path
from collections import Counter
from huggingface_hub import HfApi, hf_hub_download

BASE = Path(r"D:\NAZAR-DATA\raw\uvh26")
OUTPUT = Path(r"D:\NAZAR-DATA\processed\uvh26_pilot")
MANIFEST = BASE / "pilot_manifest.json"

REPO_ID = "iisc-aim/UVH-26"

# Canonical NAZAR vehicle taxonomy.
# IDs must remain contiguous for YOLO.
CATEGORY_MAP = {
    1: 0,  # Hatchback -> car
    2: 0,  # Sedan -> car
    3: 0,  # SUV -> car
    4: 0,  # MUV -> car
    5: 1,  # Bus -> bus
    6: 2,  # Truck -> truck
    7: 3,  # Three-wheeler -> three_wheeler
    8: 4,  # Two-wheeler -> two_wheeler
    9: 6,  # LCV -> other_vehicle
    10: 1, # Mini-bus -> bus
    11: 6, # Tempo-traveller -> other_vehicle
    12: 5, # Bicycle -> bicycle
    13: 6, # Van -> other_vehicle
    14: 6, # Others -> other_vehicle
}

CLASS_NAMES = [
    "car",
    "bus",
    "truck",
    "three_wheeler",
    "two_wheeler",
    "bicycle",
    "other_vehicle",
]

SPLIT_FOLDERS = {
    "train": "UVH-26-Train",
    "val": "UVH-26-Val",
}

def main():
    with open(MANIFEST, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    print("Indexing Hugging Face repository...")
    api = HfApi()

    repo_files = api.list_repo_tree(
        REPO_ID,
        repo_type="dataset",
        recursive=True
    )

    path_index = {
        Path(item.path).name: item.path
        for item in repo_files
        if item.path.lower().endswith(".png")
    }

    print("Indexed images:", len(path_index))

    total_downloaded = 0
    total_labels = 0

    for split, folder in SPLIT_FOLDERS.items():
        print("\n" + "=" * 60)
        print("Preparing:", split)

        split_data = manifest["splits"][split]
        images = split_data["images"]
        annotations = split_data["annotations"]

        image_dir = OUTPUT / "images" / split
        label_dir = OUTPUT / "labels" / split

        image_dir.mkdir(parents=True, exist_ok=True)
        label_dir.mkdir(parents=True, exist_ok=True)

        annotations_by_image = {}

        for ann in annotations:
            annotations_by_image.setdefault(
                ann["image_id"], []
            ).append(ann)

        split_counts = Counter()
        downloaded = 0
        missing_paths = 0
        invalid_boxes = 0
        dimension_errors = 0

        def process_image(image):
            filename = image["file_name"]
            image_id = image["id"]

            repo_path = path_index.get(filename)

            if repo_path is None:
                return ("missing", filename, None, 0, Counter())

            # Verify that the file belongs to the expected split.
            if not repo_path.startswith(folder + "/"):
                return ("mismatch", repo_path, None, 0, Counter())

            image_path = image_dir / filename

            # Reuse existing valid image to make reruns fast and idempotent.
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
                    local_dir=str(BASE)
                )
                shutil.copy2(local_path, image_path)
                img = cv2.imread(str(image_path))

            if img is None:
                raise RuntimeError(f"Cannot read downloaded image: {image_path}")

            height, width = img.shape[:2]
            if width != image["width"] or height != image["height"]:
                return ("dim_error", filename, None, 0, Counter())

            label_lines = []
            local_invalid = 0
            local_counts = Counter()

            for ann in annotations_by_image.get(image_id, []):
                category_id = ann["category_id"]

                if category_id not in CATEGORY_MAP:
                    raise ValueError(f"Unknown category ID: {category_id}")

                class_id = CATEGORY_MAP[category_id]
                x, y, box_w, box_h = ann["bbox"]

                if box_w <= 0 or box_h <= 0:
                    local_invalid += 1
                    continue

                if x < 0 or y < 0 or x + box_w > width or y + box_h > height:
                    local_invalid += 1
                    continue

                center_x = (x + box_w / 2) / width
                center_y = (y + box_h / 2) / height
                normalized_w = box_w / width
                normalized_h = box_h / height

                values = (center_x, center_y, normalized_w, normalized_h)
                if not all(0 <= value <= 1 for value in values):
                    local_invalid += 1
                    continue

                label_lines.append(
                    f"{class_id} "
                    f"{center_x:.6f} "
                    f"{center_y:.6f} "
                    f"{normalized_w:.6f} "
                    f"{normalized_h:.6f}"
                )
                local_counts[class_id] += 1

            label_path = label_dir / (Path(filename).stem + ".txt")
            label_path.write_text("\n".join(label_lines), encoding="utf-8")
            return ("ok", filename, None, local_invalid, local_counts)

        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(process_image, img) for img in images]
            for index, future in enumerate(as_completed(futures), start=1):
                status, name, _, local_invalid, local_counts = future.result()
                if status in ("missing", "mismatch"):
                    print(f"{status.upper()}: {name}")
                    missing_paths += 1
                    continue
                if status == "dim_error":
                    dimension_errors += 1
                    raise RuntimeError(f"Dimension mismatch: {name}")

                invalid_boxes += local_invalid
                split_counts.update(local_counts)
                downloaded += 1

                if index % 50 == 0 or index == len(images):
                    print(
                        f"Progress: {index}/{len(images)} "
                        f"| Downloaded: {downloaded}",
                        flush=True,
                    )

        print("\nSplit summary:", split)
        print("Images downloaded:", downloaded)
        print("Missing paths:", missing_paths)
        print("Invalid boxes:", invalid_boxes)
        print("Dimension errors:", dimension_errors)

        print("Converted class distribution:")
        for class_id, class_name in enumerate(CLASS_NAMES):
            print(
                f"{class_name}: {split_counts[class_id]}"
            )

        if missing_paths or invalid_boxes or dimension_errors:
            raise RuntimeError(
                f"Dataset preparation failed for {split}"
            )

        if downloaded != len(images):
            raise RuntimeError(
                f"Expected {len(images)} images, got {downloaded}"
            )

        total_downloaded += downloaded
        total_labels += sum(split_counts.values())

    yaml_content = f"""path: {OUTPUT.as_posix()}
train: images/train
val: images/val

names:
"""
    for class_id, name in enumerate(CLASS_NAMES):
        yaml_content += f"  {class_id}: {name}\n"

    (OUTPUT / "dataset.yaml").write_text(
        yaml_content,
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("PILOT DATASET PREPARATION COMPLETE")
    print("Total images:", total_downloaded)
    print("Total converted annotations:", total_labels)
    print("Dataset YAML:", OUTPUT / "dataset.yaml")

if __name__ == "__main__":
    main()
