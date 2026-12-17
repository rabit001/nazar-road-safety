import pytest
from app.video.video_loader import open_video
from app.video.metadata import get_video_metadata
from app.video.frame_extractor import extract_frames


def test_missing_video():
    with pytest.raises(FileNotFoundError):
        open_video("missing_video.mp4")


def test_unsupported_format(tmp_path):
    file_path = tmp_path / "video.txt"
    file_path.write_text("not a video")

    with pytest.raises(ValueError, match="Unsupported"):
        open_video(str(file_path))


def test_invalid_interval():
    with pytest.raises(ValueError):
        extract_frames(
            "sample.mp4",
            "output",
            interval_seconds=0
        )


def test_invalid_max_frames():
    with pytest.raises(ValueError):
        extract_frames(
            "sample.mp4",
            "output",
            max_frames=0
        )
