"""Video loader: opens a video file and returns VideoMeta, or fails clearly."""
import math
import os

import cv2

from core.schemas import VideoMeta


class VideoLoadError(Exception):
    """Raised when a video cannot be used for analysis."""


def load_video_meta(path) -> VideoMeta:
    path = str(path)
    if not os.path.isfile(path):
        raise VideoLoadError(f"File not found: {path}")

    cap = cv2.VideoCapture(path)
    try:
        if not cap.isOpened():
            raise VideoLoadError(f"OpenCV could not open the file (unsupported or corrupt): {path}")

        fps = float(cap.get(cv2.CAP_PROP_FPS))
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        if not math.isfinite(fps) or fps <= 0:
            raise VideoLoadError(f"Video reports an invalid FPS ({fps}): {path}")
        if frame_count <= 0:
            raise VideoLoadError(f"Video reports no frames ({frame_count}): {path}")

        ok, frame = cap.read()
        if not ok or frame is None:
            raise VideoLoadError(f"The first frame could not be decoded: {path}")

        frame_h, frame_w = frame.shape[:2]
        if (frame_w, frame_h) != (width, height):
            raise VideoLoadError(
                f"Decoded frame size {frame_w}x{frame_h} does not match "
                f"metadata size {width}x{height}: {path}"
            )
    finally:
        cap.release()

    return VideoMeta(
        path=path,
        width=width,
        height=height,
        fps=fps,
        frame_count=frame_count,
        duration_s=frame_count / fps,
    )
