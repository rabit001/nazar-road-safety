"""Train fresh YOLOv8s on the controlled 5,000-image UVH-26 dataset."""

from __future__ import annotations

from pathlib import Path
from ultralytics import YOLO

BASE_MODEL = Path(r"C:\Users\rabit.mansuri\NAZAR\ai-engine\yolov8s.pt")
DATASET_YAML = Path(r"D:\NAZAR-DATA\processed\uvh26_5k\dataset.yaml")
RUNS_PROJECT = Path(r"D:\NAZAR-DATA\runs\uvh26_5k")
RUN_NAME = "yolov8s_960_e50"


def main() -> None:
    if not BASE_MODEL.exists():
        raise FileNotFoundError(f"Base weights not found: {BASE_MODEL}")
    if not DATASET_YAML.exists():
        raise FileNotFoundError(f"Dataset YAML not found: {DATASET_YAML}")

    last_pt = RUNS_PROJECT / RUN_NAME / "weights" / "last.pt"
    model = YOLO(str(last_pt if last_pt.exists() else BASE_MODEL))
    results = model.train(
        data=str(DATASET_YAML),
        imgsz=960,
        epochs=50,
        batch=16,
        device=0,
        workers=0,
        amp=True,
        patience=12,
        seed=42,
        cache=False,
        resume=last_pt.exists(),
        project=str(RUNS_PROJECT),
        name=RUN_NAME,
        exist_ok=True,
        plots=True,
        save=True,
    )
    print("5K Training complete. Save dir:", results.save_dir)


if __name__ == "__main__":
    main()
