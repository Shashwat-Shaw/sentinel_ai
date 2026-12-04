"""Tests for detection/human_detector.py. Run: python -m tests.test_human_detector"""
import os

import numpy as np

from config.settings import Settings
from detection.human_detector import HumanDetector, results_to_detections
from video.frame_processor import FrameProcessor
from video.video_loader import load_video_meta

CLIP = "data/walk_01.mp4"
passed = []


def record(name):
    passed.append(name)
    print("PASS", name)


def main():
    # Synthetic: exact scaling back to original pixels
    boxes = np.array([[100.0, 50.0, 200.0, 250.0]])
    kpts = np.zeros((1, 17, 3))
    kpts[0, 5] = [150.0, 80.0, 0.9]
    dets = results_to_detections(boxes, np.array([0.8]), np.array([7.0]), kpts, 12, 1.2, 0.5)
    d = dets[0]
    assert d.box == (200.0, 100.0, 400.0, 500.0), d.box
    assert (d.keypoints[5].x, d.keypoints[5].y, d.keypoints[5].confidence) == (300.0, 160.0, 0.9)
    assert d.track_id == 7 and d.frame_idx == 12 and d.t == 1.2 and d.confidence == 0.8
    assert len(d.keypoints) == 17
    record("synthetic: coordinates divided by scale, confidences untouched")

    dets = results_to_detections(boxes, np.array([0.8]), None, kpts, 0, 0.0, 1.0)
    assert dets[0].track_id is None and dets[0].box == (100.0, 50.0, 200.0, 250.0)
    record("synthetic: no tracker ids -> track_id None; scale 1.0 unchanged")

    assert results_to_detections(np.zeros((0, 4)), np.zeros(0), None, np.zeros((0, 17, 3)), 0, 0.0, 1.0) == []
    record("synthetic: empty result")

    if os.path.isfile(CLIP):
        meta = load_video_meta(CLIP)
        fp = FrameProcessor(meta, Settings())
        det = HumanDetector(Settings())
        total = 0
        with_id = 0
        for n, frame in enumerate(fp.frames()):
            if n >= 8:
                break
            dets = det.detect(frame)
            for p in dets:
                assert len(p.keypoints) == 17
                x1, y1, x2, y2 = p.box
                assert x1 < x2 and y1 < y2
                assert -5 <= x1 and x2 <= meta.width + 5 and -5 <= y1 and y2 <= meta.height + 5, p.box
                total += 1
                with_id += p.track_id is not None
        assert total > 0, "no people detected on the real clip (not a pass)"
        print(f"     8 processed frames: {total} detections, {with_id} with a track id")
        assert with_id > 0
        record("real clip: 17 keypoints, boxes inside original frame, ids present")
    else:
        print("SKIP real clip (data/walk_01.mp4 not found)")

    print(f"{len(passed)} checks passed")


if __name__ == "__main__":
    main()
