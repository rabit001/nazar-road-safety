from pathlib import Path
import cv2

SUPPORTED_FORMATS = {".mp4", ".avi", ".mov", ".mkv"}

def open_video(video_path: str):
    path = Path(video_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Video not found: {path}")

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError("Unsupported video format")

    capture = cv2.VideoCapture(str(path))

    if not capture.isOpened():
        capture.release()
        raise ValueError("Unable to open video file")

    return capture
