from ultralytics import YOLO
import cv2

# Original COCO class IDs supported by YOLOv8
TARGET_CLASSES = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
}

def generate_tiles(width, height, tile_size=1024, overlap=0.2):
    step = int(tile_size * (1 - overlap))

    x_positions = list(range(0, max(1, width - tile_size + 1), step))
    y_positions = list(range(0, max(1, height - tile_size + 1), step))

    if not x_positions or x_positions[-1] + tile_size < width:
        x_positions.append(max(0, width - tile_size))

    if not y_positions or y_positions[-1] + tile_size < height:
        y_positions.append(max(0, height - tile_size))

    tiles = []

    for y in sorted(set(y_positions)):
        for x in sorted(set(x_positions)):
            x2 = min(x + tile_size, width)
            y2 = min(y + tile_size, height)
            tiles.append((x, y, x2, y2))

    return tiles

def calculate_iou(box_a, box_b):
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])

    intersection = max(0, x2 - x1) * max(0, y2 - y1)

    area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
    area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])

    union = area_a + area_b - intersection

    return intersection / union if union > 0 else 0

def remove_duplicate_detections(detections, iou_threshold=0.45):
    kept = []

    for class_name in TARGET_CLASSES.values():
        class_detections = [
            item for item in detections
            if item["class_name"] == class_name
        ]

        class_detections.sort(
            key=lambda item: item["confidence"],
            reverse=True
        )

        while class_detections:
            best = class_detections.pop(0)
            kept.append(best)

            class_detections = [
                item for item in class_detections
                if calculate_iou(
                    best["bbox"], item["bbox"]
                ) < iou_threshold
            ]

    return kept

class ObjectDetector:

    def __init__(self, model_path="yolov8s.pt"):
        self.model = YOLO(model_path)

    def detect(self, image_path, confidence=0.25):
        results = self.model.predict(
            source=image_path,
            conf=confidence,
            imgsz=1280,
            classes=list(TARGET_CLASSES.keys()),
            verbose=False
        )

        detections = []

        for result in results:
            for box in result.boxes:
                class_id = int(box.cls[0])

                detections.append({
                    "class_id": class_id,
                    "class_name": TARGET_CLASSES[class_id],
                    "confidence": round(float(box.conf[0]), 4),
                    "bbox": [
                        round(float(value), 2)
                        for value in box.xyxy[0].tolist()
                    ]
                })

        return detections

    def detect_tiled(
        self,
        image_path,
        confidence=0.15,
        tile_size=1024,
        overlap=0.2
    ):
        image = cv2.imread(str(image_path))

        if image is None:
            raise ValueError(f"Unable to read image: {image_path}")

        height, width = image.shape[:2]

        tiles = generate_tiles(
            width, height, tile_size, overlap
        )

        detections = []

        for x1, y1, x2, y2 in tiles:
            crop = image[y1:y2, x1:x2]

            results = self.model.predict(
                source=crop,
                conf=confidence,
                imgsz=1280,
                classes=list(TARGET_CLASSES.keys()),
                verbose=False
            )

            for result in results:
                for box in result.boxes:
                    class_id = int(box.cls[0])
                    bx1, by1, bx2, by2 = box.xyxy[0].tolist()

                    detections.append({
                        "class_id": class_id,
                        "class_name": TARGET_CLASSES[class_id],
                        "confidence": round(float(box.conf[0]), 4),
                        "bbox": [
                            round(bx1 + x1, 2),
                            round(by1 + y1, 2),
                            round(bx2 + x1, 2),
                            round(by2 + y1, 2)
                        ]
                    })

        return remove_duplicate_detections(detections)
