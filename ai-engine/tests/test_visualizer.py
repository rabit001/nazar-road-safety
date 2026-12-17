import cv2
from app.detection.visualizer import draw_detections

def test_draw_detections(tmp_path):
    image_path = tmp_path / "input.jpg"
    output_path = tmp_path / "output" / "detected.jpg"

    image = cv2.imread("data/test/traffic.jpg")
    assert image is not None

    assert cv2.imwrite(str(image_path), image)

    detections = [
        {
            "class_name": "person",
            "confidence": 0.95,
            "bbox": [100, 100, 300, 400]
        }
    ]

    result = draw_detections(
        str(image_path),
        detections,
        str(output_path)
    )

    assert output_path.exists()
    assert result == str(output_path)

    output_image = cv2.imread(str(output_path))
    assert output_image is not None
    assert output_image.shape == image.shape
