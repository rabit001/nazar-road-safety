"""Seven-class vehicle detector for NAZAR M9.2.

Note: This detector is vehicle-only (car, bus, truck, three_wheeler,
two_wheeler, bicycle, other_vehicle). Pedestrian detection is NOT supplied
by this checkpoint.
"""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Any

from ultralytics import YOLO

from app.detection.object_detector import ObjectDetector

VEHICLE_CLASSES: dict[int, str] = {
    0: "car",
    1: "bus",
    2: "truck",
    3: "three_wheeler",
    4: "two_wheeler",
    5: "bicycle",
    6: "other_vehicle",
}


@dataclass(slots=True)
class VehicleDetectorConfig:
    """Configuration for the 7-class NAZAR vehicle detector."""

    model_path: str | None = None
    confidence: float = 0.25
    imgsz: int = 1280
    iou: float = 0.45

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0")
        if self.imgsz <= 0:
            raise ValueError("imgsz must be greater than zero")
        if not 0.0 <= self.iou <= 1.0:
            raise ValueError("iou must be between 0.0 and 1.0")

    def resolve_model_path(self) -> Path:
        raw = self.model_path or os.getenv("NAZAR_VEHICLE_MODEL_PATH")
        if not raw or not str(raw).strip():
            raise ValueError(
                "Vehicle model path is not configured. "
                "Set NAZAR_VEHICLE_MODEL_PATH or pass model_path."
            )
        path = Path(raw)
        if not path.is_file():
            raise FileNotFoundError(f"Vehicle model checkpoint not found: {path}")
        return path


class VehicleDetector:
    """YOLOv8s 7-class vehicle detector returning normalized NAZAR detections."""

    def __init__(self, config: VehicleDetectorConfig | None = None) -> None:
        self.config = config or VehicleDetectorConfig()
        resolved_path = self.config.resolve_model_path()
        self.model = YOLO(str(resolved_path))

    def detect(
        self,
        source: Any,
        confidence: float | None = None,
    ) -> list[dict[str, Any]]:
        """Run inference on an image path or numpy frame and return normalized detections."""
        conf = self.config.confidence if confidence is None else float(confidence)
        if not 0.0 <= conf <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0")

        results = self.model.predict(
            source=source,
            conf=conf,
            imgsz=self.config.imgsz,
            iou=self.config.iou,
            classes=list(VEHICLE_CLASSES.keys()),
            verbose=False,
        )

        detections: list[dict[str, Any]] = []
        for result in results:
            for box in result.boxes:
                class_id = int(box.cls[0])
                if class_id not in VEHICLE_CLASSES:
                    continue
                score = round(float(box.conf[0]), 4)
                if score < conf:
                    continue
                detections.append(
                    {
                        "class_id": class_id,
                        "class_name": VEHICLE_CLASSES[class_id],
                        "confidence": score,
                        "bbox": [
                            round(float(value), 2)
                            for value in box.xyxy[0].tolist()
                        ],
                    }
                )
        return detections


def create_detector(
    detector_type: str = "coco",
    **kwargs: Any,
):
    """Explicitly select 'coco' (default), 'vehicle', or 'combined' detector."""
    if detector_type == "coco":
        return ObjectDetector(**kwargs)
    if detector_type == "vehicle":
        config = kwargs.pop("config", None) or VehicleDetectorConfig(**kwargs)
        return VehicleDetector(config=config)
    if detector_type == "combined":
        from app.detection.combined_detector import (
            CombinedDetector,
            CombinedDetectorConfig,
        )

        config = kwargs.pop("config", None) or CombinedDetectorConfig(**kwargs)
        return CombinedDetector(config=config)
    raise ValueError(
        f"Unsupported detector_type '{detector_type}'. Expected 'coco', 'vehicle', or 'combined'."
    )
