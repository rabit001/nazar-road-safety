import json
import cv2
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download

repo_id = "iisc-aim/UVH-26"
base = Path(r"D:\NAZAR-DATA\raw\uvh26")

api = HfApi()

print("Reading repository file index...")

repo_files = api.list_repo_tree(
    repo_id,
    repo_type="dataset",
    recursive=True
)

path_index = {
    Path(item.path).name: item.path
    for item in repo_files
    if item.path.lower().endswith(".png")
}

print("Indexed image files:", len(path_index))

splits = {
    "train": "UVH-26-Train/UVH-26-MV-Train.json",
    "val": "UVH-26-Val/UVH-26-MV-Val.json",
}

for split, json_file in splits.items():
    print("\n" + "=" * 55)
    print("Testing", split, "image downloads")

    with open(base / json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    for image in data["images"][:5]:
        filename = image["file_name"]
        actual_repo_path = path_index.get(filename)

        if actual_repo_path is None:
            print("NOT FOUND:", filename)
            continue

        local_path = hf_hub_download(
            repo_id=repo_id,
            filename=actual_repo_path,
            repo_type="dataset",
            local_dir=str(base)
        )

        img = cv2.imread(local_path)

        if img is None:
            print("IMAGE READ FAILED:", filename)
            continue

        height, width = img.shape[:2]

        matches = (
            width == image["width"]
            and height == image["height"]
        )

        print(
            "OK" if matches else "DIMENSION MISMATCH",
            filename,
            "| Path:", actual_repo_path,
            "| Actual:", width, "x", height,
            "| Expected:", image["width"], "x", image["height"]
        )

print("\nImage download verification completed.")
