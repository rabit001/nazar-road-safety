
import cv2
import numpy as np
import pytest

from app.video.metadata import get_video_metadata
from app.video.frame_extractor import extract_frames
from app.video.video_processor import process_video


def create_test_video(path):
    width, height = 320, 240
    fps = 10
    frame_count = 30

    writer = cv2.VideoWriter(
        str(path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height)
    )

    if not writer.isOpened():
        pytest.skip("Video writer is unavailable")

    try:
        for index in range(frame_count):
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            frame[:] = (index * 5 % 255, 100, 150)
            writer.write(frame)
    finally:
        writer.release()


def test_video_metadata(tmp_path):
    video = tmp_path / "sample.mp4"
    create_test_video(video)

    metadata = get_video_metadata(str(video))

    assert metadata["width"] == 320
    assert metadata["height"] == 240
    assert metadata["frame_count"] == 30
    assert metadata["fps"] == pytest.approx(10.0, abs=0.1)


def test_frame_extraction(tmp_path):
    video = tmp_path / "sample.mp4"
    output = tmp_path / "frames"

    create_test_video(video)

    frames = extract_frames(
        str(video),
        str(output),
        interval_seconds=1
    )

    assert len(frames) == 3

    for frame_path in frames:
        assert (tmp_path / "frames" / frame_path.split("/")[-1].split("\\")[-1]).exists()


def test_complete_video_processing(tmp_path):
    video = tmp_path / "sample.mp4"
    output = tmp_path / "processed"

    create_test_video(video)

    result = process_video(
        str(video),
        str(output),
        interval_seconds=1
    )

    assert result["status"] == "completed"
    assert result["extracted_frames"] == 3
    assert result["metadata"]["frame_count"] == 30