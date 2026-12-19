from pathlib import Path
from typing import Any

import cv2
import numpy as np

from app.tracking.tracking_models import TrackRecord

_TRACK_PALETTE: tuple[tuple[int, int, int], ...] = (
    (0, 255, 0),
    (255, 165, 0),
    (0, 200, 255),
    (255, 0, 128),
    (180, 105, 255),
    (0, 255, 255),
)


def _track_color(track_id: int) -> tuple[int, int, int]:
    return _TRACK_PALETTE[abs(track_id) % len(_TRACK_PALETTE)]


def _normalize_track(track: TrackRecord | dict[str, Any]) -> dict[str, Any]:
    if isinstance(track, TrackRecord):
        return track.to_dict()
    if isinstance(track, dict):
        return track
    raise TypeError("Each track must be a TrackRecord or a dictionary")


def draw_tracks_on_image(
    image: np.ndarray,
    tracks: list[TrackRecord | dict[str, Any]],
    show_trails: bool = True,
    trail_length: int = 20,
) -> np.ndarray:
    """Draw tracked bounding boxes, IDs, class names, confidences, and optional trails."""
    if image is None or not isinstance(image, np.ndarray):
        raise ValueError("image must be a valid numpy.ndarray")
    if trail_length <= 0:
        raise ValueError("trail_length must be greater than zero")

    annotated = image.copy()

    for raw_track in tracks:
        track = _normalize_track(raw_track)
        if track.get("state") == "lost":
            continue

        track_id = int(track["track_id"])
        color = _track_color(track_id)
        x1, y1, x2, y2 = map(int, track["bbox"])
        label = (
            f"ID:{track_id} "
            f"{track['class_name']} "
            f"{float(track['confidence']):.2f}"
        )

        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            annotated,
            label,
            (x1, max(y1 - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )

        if show_trails:
            history = track.get("history", [])
            recent = history[-trail_length:]
            points = [
                (int(pt["center"][0]), int(pt["center"][1]))
                for pt in recent
                if "center" in pt and len(pt["center"]) == 2
            ]
            for idx in range(1, len(points)):
                cv2.line(annotated, points[idx - 1], points[idx], color, 2)

    return annotated


def draw_tracks(
    image_path: str,
    tracks: list[TrackRecord | dict[str, Any]],
    output_path: str,
    show_trails: bool = True,
    trail_length: int = 20,
) -> str:
    """Read an image, draw tracking overlays, and write the result to output_path."""
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError(f"Unable to read image: {image_path}")

    annotated = draw_tracks_on_image(
        image=image,
        tracks=tracks,
        show_trails=show_trails,
        trail_length=trail_length,
    )

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    if not cv2.imwrite(str(output), annotated):
        raise OSError(f"Unable to save output image: {output}")

    return str(output)
