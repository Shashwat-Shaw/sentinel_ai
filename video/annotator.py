"""Annotated video (spec 5.1 Finalise, 12.4, D15). Drawing + H.264 re-encode only.

AnnotatedVideoWriter draws boxes and track IDs on a COPY of the original frame and
writes mp4v (OpenCV). reencode_h264 converts that file to browser-playable H.264
with the ffmpeg binary bundled in imageio-ffmpeg.
"""
import os
import subprocess

import cv2

# BGR colours, picked by track ID so a person keeps the same colour.
_PALETTE = [(0, 200, 0), (0, 140, 255), (255, 120, 0), (200, 0, 200),
            (0, 220, 220), (60, 60, 255), (255, 200, 0), (150, 255, 100)]
_NO_ID_COLOUR = (160, 160, 160)


class AnnotatorError(Exception):
    """Drawing, writing or re-encoding the annotated video failed."""


class AnnotatedVideoWriter:
    def __init__(self, raw_path: str, fps: float):
        self.raw_path = raw_path
        self.fps = float(fps)
        self.frames_written = 0
        self._writer = None
        os.makedirs(os.path.dirname(raw_path) or ".", exist_ok=True)

    def write(self, original, detections) -> None:
        """Draw on a copy of `original` (BGR) and append it. `original` is not modified."""
        img = original.copy()
        h, w = img.shape[:2]
        thick = max(1, round(h / 400))
        scale = max(0.4, h / 700)
        for d in detections:
            x1, y1, x2, y2 = (int(round(v)) for v in d.box)
            if d.track_id is None:
                cv2.rectangle(img, (x1, y1), (x2, y2), _NO_ID_COLOUR, thick)
                continue
            colour = _PALETTE[d.track_id % len(_PALETTE)]
            cv2.rectangle(img, (x1, y1), (x2, y2), colour, thick)
            label = f"ID {d.track_id}"
            (tw, th), base = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)
            top = max(0, y1 - th - base - 2)
            cv2.rectangle(img, (x1, top), (x1 + tw + 4, top + th + base + 2), colour, -1)
            cv2.putText(img, label, (x1 + 2, top + th + 1), cv2.FONT_HERSHEY_SIMPLEX,
                        scale, (0, 0, 0), thick, cv2.LINE_AA)
        if self._writer is None:
            self._writer = cv2.VideoWriter(
                self.raw_path, cv2.VideoWriter_fourcc(*"mp4v"), self.fps, (w, h))
            if not self._writer.isOpened():
                self._writer = None
                raise AnnotatorError(f"cannot open video writer for {self.raw_path}")
        self._writer.write(img)
        self.frames_written += 1

    def close(self) -> None:
        if self._writer is not None:
            self._writer.release()
            self._writer = None


def reencode_h264(raw_path: str, out_path: str, settings) -> None:
    """Re-encode raw_path to H.264 (yuv420p, even size, faststart). Raises AnnotatorError."""
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:  # missing package or binary
        raise AnnotatorError(f"ffmpeg not available: {e}") from e
    cmd = [exe, "-y", "-loglevel", "error", "-i", raw_path,
           "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
           "-c:v", "libx264", "-preset", settings.h264_preset,
           "-crf", str(settings.h264_crf), "-pix_fmt", "yuv420p",
           "-an", "-movflags", "+faststart", out_path]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=settings.reencode_timeout_s)
    except subprocess.TimeoutExpired as e:
        raise AnnotatorError(f"ffmpeg timed out after {settings.reencode_timeout_s} s") from e
    except OSError as e:
        raise AnnotatorError(f"ffmpeg could not start: {e}") from e
    if r.returncode != 0:
        tail = " ".join(r.stderr.strip().splitlines()[-3:])
        raise AnnotatorError(f"ffmpeg exit code {r.returncode}: {tail}")
    if not os.path.exists(out_path) or os.path.getsize(out_path) == 0:
        raise AnnotatorError("ffmpeg produced no output file")
