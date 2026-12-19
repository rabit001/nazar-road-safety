"""Fix the 35 null-byte label files and 5 dimension-mismatched label files in uvh26_full."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from prepare_uvh26_pilot import CATEGORY_MAP

RAW_COCO = Path(r"D:\NAZAR-DATA\raw\uvh26\UVH-26-Train\UVH-26-MV-Train.json")
LBL_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_full\labels\train")
BACKUP_DIR = Path(r"D:\NAZAR-DATA\processed\uvh26_full\_backup_labels")
DIM_MISMATCH_NAMES = {"22876.png", "368738.png", "163302.png", "671644.png", "803489.png"}


def main() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    with open(RAW_COCO, "r", encoding="utf-8") as f:
        coco = json.load(f)

    anns_by_img: dict[int, list[dict]] = {}
    for ann in coco["annotations"]:
        anns_by_img.setdefault(ann["image_id"], []).append(ann)

    fixed_null = 0
    fixed_dim = 0

    for image in coco["images"]:
        fname = image["file_name"]
        lbl_path = LBL_DIR / f"{Path(fname).stem}.txt"
        content = lbl_path.read_text(encoding="utf-8", errors="replace")

        is_null = "\x00" in content or not content.strip()
        is_dim = fname in DIM_MISMATCH_NAMES
        if not is_null and not is_dim:
            continue

        shutil.copy2(lbl_path, BACKUP_DIR / lbl_path.name)

        w, h = image["width"], image["height"]
        lines = []
        for ann in anns_by_img.get(image["id"], []):
            cid = CATEGORY_MAP[ann["category_id"]]
            x, y, bw, bh = ann["bbox"]
            cx = (x + bw / 2) / w
            cy = (y + bh / 2) / h
            nw = bw / w
            nh = bh / h
            lines.append(f"{cid} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}")

        lbl_path.write_text("\n".join(lines), encoding="utf-8")
        if is_null:
            fixed_null += 1
        if is_dim:
            fixed_dim += 1

    print(f"Backed up to {BACKUP_DIR}")
    print(f"Fixed null-byte label files: {fixed_null}")
    print(f"Fixed dim-mismatch label files: {fixed_dim}")


if __name__ == "__main__":
    main()
