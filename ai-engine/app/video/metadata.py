from app.video.video_loader import open_video

def get_video_metadata(video_path: str) -> dict:
    capture = open_video(video_path)

    try:
        fps = capture.get(5)
        frame_count = int(capture.get(7))
        width = int(capture.get(3))
        height = int(capture.get(4))

        if fps <= 0 or frame_count <= 0:
            raise ValueError("Invalid video metadata")

        duration = frame_count / fps

        return {
            "filename": video_path,
            "fps": round(fps, 2),
            "frame_count": frame_count,
            "width": width,
            "height": height,
            "duration_seconds": round(duration, 2)
        }

    finally:
        capture.release()
