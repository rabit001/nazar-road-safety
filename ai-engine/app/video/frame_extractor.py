from pathlib import Path
import cv2

from app.video.video_loader import open_video


def extract_frames(
    video_path: str,
    output_dir: str,
    interval_seconds: float = 1.0,
    max_frames: int | None = None
) -> list[str]:

    if interval_seconds <= 0:
        raise ValueError("Interval must be greater than zero")

    if max_frames is not None and max_frames <= 0:
        raise ValueError("max_frames must be greater than zero")

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    capture = open_video(video_path)
    saved_frames = []

    try:
        fps = capture.get(cv2.CAP_PROP_FPS)

        if fps <= 0:
            raise ValueError("Invalid video FPS")

        interval = max(1, round(fps * interval_seconds))
        frame_index = 0

        while True:
            success, frame = capture.read()

            if not success:
                break

            if frame_index % interval == 0:
                frame_name = f"frame_{frame_index:06d}.jpg"
                frame_path = output / frame_name

                if not cv2.imwrite(str(frame_path), frame):
                    raise OSError(f"Could not save frame: {frame_path}")

                saved_frames.append(str(frame_path))

                if max_frames is not None and len(saved_frames) >= max_frames:
                    break

            frame_index += 1

    finally:
        capture.release()

    if not saved_frames:
        raise ValueError("No frames could be extracted")

    return saved_frames
