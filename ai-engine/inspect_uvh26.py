from huggingface_hub import HfApi

repo_id = "iisc-aim/UVH-26"
api = HfApi()

files = list(
    api.list_repo_tree(
        repo_id,
        repo_type="dataset",
        recursive=True
    )
)

print(f"Total entries: {len(files)}")

for item in files:
    path = getattr(item, "path", "")
    size = getattr(item, "size", None)

    if size is not None:
        print(f"{size / (1024 * 1024):.2f} MB | {path}")
    else:
        print(f"Folder | {path}")
