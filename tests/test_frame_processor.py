"""Tests for video/frame_processor.py. Run: python -m tests.test_frame_processor"""
import math
import os

import numpy as np

from config.settings import Settings
from video.frame_processor import (FrameProcessor, choose_timestamp,
                                   compute_stride, resize_for_processing)
from video.video_loader import load_video_meta

CLIP = "data/walk_01.mp4"
passed = []


def record(name):
    passed.append(name)
    print("PASS", name)


def collect(meta, settings):
    fp = FrameProcessor(meta, settings)
    rows = []
    for f in fp.frames():
        rows.append((f.idx, f.t, f.image.shape, f.original.shape, f.scale))
    return fp, rows


def main():
    for fps, expected in [(30, 3), (24, 2), (60, 6), (10, 1), (5, 1), (29.97, 3)]:
        assert compute_stride(fps, 10.0) == expected, (fps, compute_stride(fps, 10.0))
    record("stride table")

    for bad in [(0, 10), (-1, 10), (float("nan"), 10), (30, 0), (30, -5)]:
        try:
            compute_stride(*bad)
        except ValueError:
            continue
        raise AssertionError(f"ValueError not raised for {bad}")
    record("stride rejects invalid fps")

    assert choose_timestamp(1500.0, 1.0, 45, 30.0) == 1.5
    assert choose_timestamp(None, None, 10, 30.0) == 10 / 30.0
    assert choose_timestamp(float("nan"), None, 10, 30.0) == 10 / 30.0
    assert choose_timestamp(-5.0, None, 10, 30.0) == 10 / 30.0
    assert choose_timestamp(0.0, 0.5, 10, 30.0) == 10 / 30.0      # zero after frame 0
    assert choose_timestamp(0.0, None, 0, 30.0) == 0.0             # zero at frame 0 is valid
    assert choose_timestamp(900.0, 1.0, 30, 30.0) == 1.0           # not monotonic -> idx/fps
    record("timestamp rules")

    img = np.zeros((432, 768, 3), dtype=np.uint8)
    out, scale = resize_for_processing(img, 640)
    assert out.shape == (360, 640, 3), out.shape
    assert abs(scale - 640 / 768) < 1e-9
    x, y = 320 / scale, 180 / scale
    assert abs(x - 384) < 1e-6 and abs(y - 216) < 1e-6
    record("resize 768x432 -> 640x360, coordinates map back")

    out, scale = resize_for_processing(img, 0)
    assert out is img and scale == 1.0
    out, scale = resize_for_processing(img, 1000)
    assert out is img and scale == 1.0
    record("resize disabled, and never upscales")

    if os.path.isfile(CLIP):
        meta = load_video_meta(CLIP)
        fp, rows = collect(meta, Settings(target_fps=10.0, processing_max_side=640))
        assert fp.stride == 3 and abs(fp.output_fps - 10.0) < 1e-9
        expected = math.ceil(meta.frame_count / 3)
        assert abs(len(rows) - expected) <= 1, (len(rows), expected)
        assert all(r[0] % 3 == 0 for r in rows)
        ts = [r[1] for r in rows]
        assert all(b > a for a, b in zip(ts, ts[1:])), "timestamps not strictly increasing"
        assert rows[0][2] == (360, 640, 3) and rows[0][3] == (432, 768, 3)
        dev = max(abs(r[1] - r[0] / meta.fps) for r in rows)
        assert dev < 0.1, dev
        print(f"     stride 3: {len(rows)} frames, last t {ts[-1]:.3f} s, max |t - idx/fps| {dev:.4f} s")
        record("real clip, stride 3")

        fp, rows = collect(meta, Settings(target_fps=30.0, processing_max_side=0))
        assert fp.stride == 1 and abs(len(rows) - meta.frame_count) <= 1
        assert rows[0][2] == rows[0][3] and rows[0][4] == 1.0
        record("real clip, stride 1, no resize")
    else:
        print("SKIP real clip tests (data/walk_01.mp4 not found)")

    print(f"{len(passed)} checks passed")


if __name__ == "__main__":
    main()
