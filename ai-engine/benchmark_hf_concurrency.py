"""Benchmark Hugging Face download concurrency (8, 12, 16 workers) on missing UVH-26 images."""

from __future__ import annotations

import json
import shutil
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download

RAW_BASE = Path(r"D:\NAZAR-DATA\raw\uvh26")
TRAIN_COCO_JSON = RAW_BASE / "UVH-26-Train" / "UVH-26-MV-Train.json"
FULL_IMAGES_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_full\images\train")
REPO_ID = "iisc-aim/UVH-26"
SAMPLE_PER_WORKER = 24


def main() -> None:
    with open(TRAIN_COCO_JSON, "r", encoding="utf-8") as f:
        images = json.load(f)["images"]

    existing = {p.name for p in FULL_IMAGES_DIR.glob("*.png")}
    missing = [img["file_name"] for img in images if img["file_name"] not in existing]
    print(f"Existing: {len(existing)} | Missing: {len(missing)}")

    api = HfApi()
    repo_files = api.list_repo_tree(REPO_ID, repo_type="dataset", recursive=True)
    path_index = {
        Path(item.path).name: item.path
        for item in repo_files
        if item.path.lower().endswith(".png") and item.path.startswith("UVH-26-Train/")
    }

    offset = 0
    for workers in (8, 12, 16):
        batch = missing[offset : offset + SAMPLE_PER_WORKER]
        offset += SAMPLE_PER_WORKER
        if not batch:
            break

        def download_one(fname: str) -> bool:
            repo_path = path_index[fname]
            for attempt in range(3):
                try:
                    local_path = hf_hub_download(
                        repo_id=REPO_ID,
                        filename=repo_path,
                        repo_type="dataset",
                        local_dir=str(RAW_BASE),
                    )
                    shutil.copy2(local_path, FULL_IMAGES_DIR / fname)
                    return True
                except Exception:
                    time.sleep(2 ** attempt)
            return False

        t0 = time.perf_counter()
        ok = 0
        fail = 0
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for fut in as_completed([ex.submit(download_one, fn) for fn in batch]):
                if fut.result():
                    ok += 1
                else:
                    fail += 1
        elapsed = time.perf_counter() - t0
        print(f"workers={workers}: ok={ok}, fail={fail}, elapsed={elapsed:.2f}s, speed={ok/elapsed:.2f} img/s")


if __name__ == "__main__":
    main()
