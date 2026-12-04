"""Frame processor: stride, timestamps and resize. Yields FrameContext objects (spec 5.1)."""
import math

import cv2

from config.settings import Settings
from core.schemas import FrameContext, VideoMeta
from video.video_loader import VideoLoadError


def compute_stride(video_fps: float, target_fps: float) -> int:
    if not math.isfinite(video_fps) or video_fps <= 0:
        raise ValueError(f"invalid video fps: {video_fps}")
    if not math.isfinite(target_fps) or target_fps <= 0:
        raise ValueError(f"invalid target fps: {target_fps}")
    return max(1, round(video_fps / target_fps))


def choose_timestamp(pos_msec, last_t, idx: int, fps: float) -> float:
    """Decoder timestamp if valid and monotonic, otherwise idx / fps."""
    fallback = idx / fps
    if pos_msec is None or not math.isfinite(pos_msec):
        return fallback
    t = pos_msec / 1000.0
    if t < 0 or (idx > 0 and t <= 0):
        return fallback
    if last_t is not None and t <= last_t:
        return fallback
    return t


def resize_for_processing(frame, max_side: int):
    """Shrink so the longest side is max_side. Returns (image, scale). Never upscales."""
    h, w = frame.shape[:2]
    longest = max(h, w)
    if max_side <= 0 or longest <= max_side:
        return frame, 1.0
    factor = max_side / longest
    new_w = max(1, round(w * factor))
    new_h = max(1, round(h * factor))
    image = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
    return image, new_w / w


class FrameProcessor:
    def __init__(self, meta: VideoMeta, settings: Settings = None):
        self.meta = meta
        self.settings = settings or Settings()
        self.stride = compute_stride(meta.fps, self.settings.target_fps)
        # Output video FPS so playback time matches real time (spec 5.1, Finalise).
        self.output_fps = meta.fps / self.stride

    def frames(self):
        cap = cv2.VideoCapture(self.meta.path)
        if not cap.isOpened():
            raise VideoLoadError(f"OpenCV could not open the file: {self.meta.path}")
        try:
            idx = 0
            last_t = None
            while True:
                if not cap.grab():
                    break
                if idx % self.stride == 0:
                    ok, frame = cap.retrieve()
                    if not ok or frame is None:
                        break
                    t = choose_timestamp(cap.get(cv2.CAP_PROP_POS_MSEC), last_t, idx, self.meta.fps)
                    last_t = t
                    image, scale = resize_for_processing(frame, self.settings.processing_max_side)
                    yield FrameContext(idx=idx, t=t, image=image, scale=scale, original=frame)
                idx += 1
        finally:
            cap.release()
