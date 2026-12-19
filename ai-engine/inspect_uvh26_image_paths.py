from huggingface_hub import HfApi

api = HfApi()
repo_id = "iisc-aim/UVH-26"

for split in ["UVH-26-Train", "UVH-26-Val"]:
    print("\n" + "=" * 55)
    print(split)

    items = api.list_repo_tree(
        repo_id,
        repo_type="dataset",
        path_in_repo=split,
        recursive=True,
        expand=False
    )

    image_count = 0
    samples = []

    for item in items:
        path = getattr(item, "path", "")

        if path.lower().endswith(".png"):
            image_count += 1
            if len(samples) < 5:
                samples.append(path)

    print("Image count:", image_count)
    print("Sample paths:")
    for path in samples:
        print(path)
