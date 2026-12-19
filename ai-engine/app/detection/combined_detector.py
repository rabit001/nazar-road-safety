"""Combined 8-class vehicle + pedestrian detector for NAZAR M10.5.

Canonical class IDs:
  0..6: NAZAR vehicle classes (from VehicleDetector)
  7:    pedestrian (from separate pedestrian-only checkpoint)
"""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Any

from ultralytics import YOLO

from app.detection.vehicle_detector import (
    VEHICLE_CLASSES,
    VehicleDetector,
    VehicleDetectorConfig,
)

COMBINED_CLASSES: dict[int, str] = {
    **VEHICLE_CLASSES,
    7: "pedestrian",
}
PEDESTRIAN_CLASS_ID = 7


@dataclass(slots=True)
class CombinedDetectorConfig:
    """Configuration for CombinedDetector."""

    vehicle_model_path: str | None = None
    pedestrian_model_path: str | None = None
    vehicle_confidence: float = 0.25
    pedestrian_confidence: float = 0.15
    vehicle_imgsz: int = 1280
    pedestrian_imgsz: int = 640
    iou: float = 0.45

    def __post_init__(self) -> None:
        for name in ("vehicle_confidence", "pedestrian_confidence", "iou"):
            val = getattr(self, name)
            if not 0.0 <= val <= 1.0:
                raise ValueError(f"{name} must be between 0.0 and 1.0")
        if self.vehicle_imgsz <= 0 or self.pedestrian_imgsz <= 0:
            raise ValueError("image sizes must be greater than zero")

    def resolve_pedestrian_model_path(self) -> Path:
        raw = self.pedestrian_model_path or os.getenv("NAZAR_PEDESTRIAN_MODEL_PATH")
        if not raw or not str(raw).strip():
            raise ValueError(
                "Pedestrian model path is not configured. "
                "Set NAZAR_PEDESTRIAN_MODEL_PATH or pass pedestrian_model_path."
            )
        path = Path(raw)
        if not path.is_file():
            raise FileNotFoundError(f"Pedestrian model checkpoint not found: {path}")
        return path


class CombinedDetector:
    """Runs VehicleDetector (0..6) and pedestrian YOLO model (7) independently."""

    def __init__(self, config: CombinedDetectorConfig | None = None) -> None:
        self.config = config or CombinedDetectorConfig()
        veh_cfg = VehicleDetectorConfig(
            model_path=self.config.vehicle_model_path,
            confidence=self.config.vehicle_confidence,
            imgsz=self.config.vehicle_imgsz,
            iou=self.config.iou,
        )
        self.vehicle_detector = VehicleDetector(config=veh_cfg)
        ped_path = self.config.resolve_pedestrian_model_path()
        self.pedestrian_model = YOLO(str(ped_path))

    def detect(self, source: Any) -> list[dict[str, Any]]:
        """Run both models and return combined normalized detections."""
        detections = self.vehicle_detector.detect(
            source, confidence=self.config.vehicle_confidence
        )

        ped_results = self.pedestrian_model.predict(
            source=source,
            conf=self.config.pedestrian_confidence,
            imgsz=self.config.pedestrian_imgsz,
            iou=self.config.iou,
            classes=[0],
            verbose=False,
        )
        for result in ped_results:
            for box in result.boxes:
                score = round(float(box.conf[0]), 4)
                if score < self.config.pedestrian_confidence:
                    continue
                detections.append(
                    {
                        "class_id": PEDESTRIAN_CLASS_ID,
                        "class_name": "pedestrian",
                        "confidence": score,
                        "bbox": [
                            round(float(value), 2)
                            for value in box.xyxy[0].tolist()
                        ],
                    }
                )
        return detections
