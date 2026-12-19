from huggingface_hub import hf_hub_download
from pathlib import Path
import json

repo_id = "iisc-aim/UVH-26"
destination = Path(r"D:\NAZAR-DATA\raw\uvh26")
destination.mkdir(parents=True, exist_ok=True)

files = [
    "UVH-26-Train/UVH-26-MV-Train.json",
    "UVH-26-Val/UVH-26-MV-Val.json",
]

for filename in files:
    print("\n" + "=" * 65)
    print("Downloading:", filename)

    local_path = hf_hub_download(
        repo_id=repo_id,
        filename=filename,
        repo_type="dataset",
        local_dir=str(destination)
    )

    print("Saved:", local_path)

    with open(local_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print("Top-level keys:", list(data.keys()))
    print("Images:", len(data.get("images", [])))
    print("Annotations:", len(data.get("annotations", [])))

    print("\nCategories:")
    for category in data.get("categories", []):
        print(category)

    print("\nFirst image:")
    if data.get("images"):
        print(json.dumps(data["images"][0], indent=2))

    print("\nFirst annotation:")
    if data.get("annotations"):
        print(json.dumps(data["annotations"][0], indent=2))

print("\nAnnotation inspection completed.")
