from app.video.metadata import get_video_metadata
from app.video.frame_extractor import extract_frames


def process_video(
    video_path: str,
    output_dir: str,
    interval_seconds: float = 1.0,
    max_frames: int | None = None
) -> dict:

    metadata = get_video_metadata(video_path)

    frames = extract_frames(
        video_path=video_path,
        output_dir=output_dir,
        interval_seconds=interval_seconds,
        max_frames=max_frames
    )

    return {
        "status": "completed",
        "metadata": metadata,
        "extracted_frames": len(frames),
        "frames": frames
    }
