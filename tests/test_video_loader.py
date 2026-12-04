"""Tests for video/video_loader.py. Run: python -m tests.test_video_loader"""
import os
import tempfile

import cv2
import numpy as np

from video.video_loader import VideoLoadError, load_video_meta

CLIP = "data/walk_01.mp4"


class FakeCapture:
    def __init__(self, opened=True, fps=30.0, frames=100, width=640, height=480,
                 read_ok=True, frame_w=None, frame_h=None):
        self.opened = opened
        self.props = {
            cv2.CAP_PROP_FPS: fps,
            cv2.CAP_PROP_FRAME_COUNT: frames,
            cv2.CAP_PROP_FRAME_WIDTH: width,
            cv2.CAP_PROP_FRAME_HEIGHT: height,
        }
        self.read_ok = read_ok
        self.frame_w = frame_w if frame_w is not None else width
        self.frame_h = frame_h if frame_h is not None else height
        self.released = False

    def isOpened(self):
        return self.opened

    def get(self, prop):
        return self.props[prop]

    def read(self):
        if not self.read_ok:
            return False, None
        return True, np.zeros((self.frame_h, self.frame_w, 3), dtype=np.uint8)

    def release(self):
        self.released = True


def expect_error(fn, text):
    try:
        fn()
    except VideoLoadError as e:
        assert text in str(e), f"expected '{text}' in message, got: {e}"
        return
    raise AssertionError(f"VideoLoadError containing '{text}' was not raised")


def with_fake(tmp_file, **kwargs):
    real = cv2.VideoCapture
    holder = {}

    def factory(path):
        holder["cap"] = FakeCapture(**kwargs)
        return holder["cap"]

    cv2.VideoCapture = factory
    try:
        return lambda: load_video_meta(tmp_file), holder, real
    finally:
        cv2.VideoCapture = real


def run_fake(tmp_file, **kwargs):
    """Run load_video_meta with a fake capture; return (result_or_exception, fake)."""
    real = cv2.VideoCapture
    holder = {}

    def factory(path):
        holder["cap"] = FakeCapture(**kwargs)
        return holder["cap"]

    cv2.VideoCapture = factory
    try:
        try:
            return load_video_meta(tmp_file), holder["cap"]
        except VideoLoadError as e:
            return e, holder["cap"]
    finally:
        cv2.VideoCapture = real


def main():
    results = []

    def record(name):
        results.append(name)
        print("PASS", name)

    tmpdir = tempfile.mkdtemp()
    dummy = os.path.join(tmpdir, "dummy.mp4")
    with open(dummy, "wb") as f:
        f.write(b"not really a video")

    # Real clip (skipped if absent, because data/ is git-ignored)
    if os.path.isfile(CLIP):
        m = load_video_meta(CLIP)
        assert (m.width, m.height) == (768, 432), (m.width, m.height)
        assert m.fps == 30.0 and m.frame_count > 0
        assert abs(m.duration_s - m.frame_count / m.fps) < 1e-9
        record(f"real clip {CLIP}: {m.width}x{m.height}, {m.fps} fps, {m.frame_count} frames, {m.duration_s:.2f} s")
    else:
        print("SKIP real clip (data/walk_01.mp4 not found)")

    expect_error(lambda: load_video_meta(os.path.join(tmpdir, "missing.mp4")), "File not found")
    record("missing file")

    expect_error(lambda: load_video_meta(dummy), "could not open")
    record("file that is not a video")

    r, cap = run_fake(dummy, fps=0.0)
    assert isinstance(r, VideoLoadError) and "invalid FPS" in str(r) and cap.released
    record("zero fps (capture released)")

    r, cap = run_fake(dummy, frames=0)
    assert isinstance(r, VideoLoadError) and "no frames" in str(r) and cap.released
    record("zero frames")

    r, cap = run_fake(dummy, read_ok=False)
    assert isinstance(r, VideoLoadError) and "first frame" in str(r) and cap.released
    record("first frame unreadable")

    r, cap = run_fake(dummy, width=640, height=480, frame_w=320, frame_h=240)
    assert isinstance(r, VideoLoadError) and "does not match" in str(r) and cap.released
    record("size mismatch")

    r, cap = run_fake(dummy, fps=25.0, frames=250, width=640, height=480)
    assert not isinstance(r, Exception) and cap.released
    assert r.duration_s == 10.0 and (r.width, r.height) == (640, 480)
    record("valid fake video returns correct VideoMeta")

    print(f"{len(results)} checks passed")


if __name__ == "__main__":
    main()
