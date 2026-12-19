# NAZAR M10.1: Pedestrian Detection Dataset Research & Audit

## 1. Dataset Comparison

| Dataset | Indian Road Scenes | Distinguishes `person` vs `rider` | Format | Split Size (Approx.) | License |
| :--- | :---: | :---: | :--- | :--- | :--- |
| **IDD Detection** (`idd.insaan.iiit.ac.in`) | **Yes** (Hyderabad, Bangalore, outskirts) | **Yes** (`person` vs `rider`, `bicycle`, `motorcycle`) | PASCAL VOC XML | ~31.5k train / ~10.2k val / ~4.8k test | Academic / Non-commercial (EULA) |
| **BDD100K** | No (US roads) | Yes (`pedestrian`, `rider`) | JSON | 70k train / 10k val / 20k test | BSD-3-Clause (with terms) |
| **Cityscapes** | No (European roads) | Yes (`person`, `rider`) | JSON polygons | 2,975 train / 500 val / 1,525 test | Academic / Non-commercial |
| **COCO** | Mixed (general) | **No** (all `person`) | JSON | 118k train / 5k val | CC BY 4.0 |

**Recommendation:** **India Driving Dataset (IDD) Detection** is the strongest candidate because it captures Indian urban and rural/outskirt road conditions and explicitly separates `person` (pedestrian) from `rider` and two-wheelers.

## 2. License & Access Assessment

- **Access:** Requires registration and EULA acceptance at `https://idd.insaan.iiit.ac.in/`.
- **Terms:** Free for academic research and non-commercial use with attribution to IIIT Hyderabad (INSAAN). Commercial deployment requires explicit permission/licensing from IIIT Hyderabad.
- **Compliance:** Raw archives must be stored under `D:\NAZAR-DATA\raw\idd_detection\` and never committed to Git.

## 3. Proposed Pedestrian Taxonomy

The pedestrian detector will be trained as a **separate model** without modifying the existing 5K 7-class vehicle detector:

| NAZAR Pedestrian Class ID | Class Name | Source IDD Label | Notes |
| :---: | :--- | :--- | :--- |
| `0` | `pedestrian` | `person` | Pedestrians on/near roadway |

**Strict Separation Rule:** Do **not** merge `person` with `rider`, `bicycle`, or `motorcycle` / `two_wheeler`.

## 4. Storage Requirements & Download Plan

- **Available Disk Space on `D:`:** `419.64 GB` free (`511.75 GB` used).
- **Estimated Requirement:** ~25–40 GB (raw archive + extracted images/XML + YOLO-converted pedestrian subset).
- **Download Plan:**
  1. Register/login at `https://idd.insaan.iiit.ac.in/` and accept EULA.
  2. Download IDD Detection archive to `D:\NAZAR-DATA\raw\idd_detection\`.
  3. Extract outside Git, then run `ai-engine/scripts/audit_pedestrian_dataset.py` before any training.

## 5. Training Plan (Future M10.2+)

- Train a separate `YOLOv8s` pedestrian-only model (`imgsz=960` or `1280`, `epochs=50`) in `D:\NAZAR-TRAIN-ENV` using drive-sequence-disjoint train/val/test splits.
- Keep `VehicleDetector` (`best.pt`) and `ObjectDetector` (COCO) unchanged.
