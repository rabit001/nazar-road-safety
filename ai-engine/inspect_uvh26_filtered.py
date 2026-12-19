from huggingface_hub import HfApi

api = HfApi()
repo_id = "iisc-aim/UVH-26"

files = list(api.list_repo_tree(
    repo_id,
    repo_type="dataset",
    recursive=True
))

print("\n========== DATASET STRUCTURE ==========\n")

for item in files:
    path = getattr(item, "path", "")
    lower = path.lower()

    if (
        lower.endswith((".json", ".yaml", ".yml", ".txt", ".md", ".csv"))
        or "annotation" in lower
        or "majority" in lower
        or "staple" in lower
        or "readme" in lower
    ):
        size = getattr(item, "size", None)
        size_text = f"{size / (1024 * 1024):.2f} MB" if size else "Size unknown"
        print(f"{size_text} | {path}")

print("\n========== END ==========")
