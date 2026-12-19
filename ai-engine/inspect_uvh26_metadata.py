from huggingface_hub import hf_hub_download
import json

repo_id = "iisc-aim/UVH-26"

for filename in ["README.md", "dataset_infos.json"]:
    print("\n" + "=" * 60)
    print(filename)
    print("=" * 60)

    path = hf_hub_download(
        repo_id=repo_id,
        filename=filename,
        repo_type="dataset"
    )

    if filename.endswith(".json"):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        print(json.dumps(data, indent=2)[:12000])
    else:
        with open(path, "r", encoding="utf-8") as f:
            print(f.read()[:15000])
