"""Tests for detection/person_tracker.py. Run: python -m tests.test_person_tracker"""
import math
import os

import numpy as np

from config.settings import Settings
from core.schemas import PersonDetection, Posture
from detection.human_detector import HumanDetector
from detection.person_tracker import TrackStore, angle_diff_deg
from video.frame_processor import FrameProcessor
from video.video_loader import load_video_meta

CLIP = "data/walk_01.mp4"
passed = []


def record(name):
    passed.append(name)
    print("PASS", name)


def det(tid, t, cx, fy, h=100.0, w=40.0):
    return PersonDetection(frame_idx=int(round(t * 10)), t=t, track_id=tid,
                           box=(cx - w / 2, fy - h, cx + w / 2, fy),
                           confidence=0.9, keypoints=[])


def run_track(path, n, h=100.0, tid=1):
    store = TrackStore(Settings())
    last = None
    for i in range(n):
        cx, fy = path(i)
        out = store.update([det(tid, i / 10.0, cx, fy, h=h)])
        last = out[0]
    return last


def main():
    # First sample
    st = TrackStore(Settings()).update([det(1, 0.0, 120.0, 200.0)])[0]
    assert st.foot_point == (120.0, 200.0) and st.smoothed_foot_point == (120.0, 200.0)
    assert st.body_height == 100.0 and st.speed_bh_per_s == 0.0 and st.heading_deg == 0.0
    assert st.first_seen == 0.0 and st.last_seen == 0.0
    assert st.posture == Posture.UNKNOWN and st.in_zones == []
    record("first sample: foot point is bottom centre, speed 0")

    # Heading convention: 0 right, 90 down, 180 left, 270 up; speed 2.0 body heights/s
    for name, path, expect in [
        ("right", lambda i: (100 + 20 * i, 300), 0.0),
        ("down", lambda i: (200, 100 + 20 * i), 90.0),
        ("left", lambda i: (900 - 20 * i, 300), 180.0),
        ("up", lambda i: (200, 900 - 20 * i), 270.0),
    ]:
        s = run_track(path, 25)
        assert angle_diff_deg(s.heading_deg, expect) < 0.5, (name, s.heading_deg)
        assert abs(s.speed_bh_per_s - 2.0) < 0.01, (name, s.speed_bh_per_s)
    record("heading right/down/left/up = 0/90/180/270, speed 2.0 bh/s")

    s = run_track(lambda i: (100 + 20 * i, 100 + 20 * i), 25)
    assert angle_diff_deg(s.heading_deg, 45.0) < 0.5
    assert abs(s.speed_bh_per_s - 2.0 * math.sqrt(2)) < 0.02
    record("diagonal: heading 45, speed 2.83")

    s = run_track(lambda i: (100 + 20 * i, 300), 25, h=200.0)
    assert abs(s.speed_bh_per_s - 1.0) < 0.01
    record("speed is normalised by body height")

    s = run_track(lambda i: (200, 300), 20)
    assert s.speed_bh_per_s == 0.0 and s.heading_deg == 0.0
    record("stationary: speed exactly 0, heading unchanged")

    s = run_track(lambda i: (200 + (2 if i % 2 else -2), 300), 30)
    assert s.speed_bh_per_s < 0.1, s.speed_bh_per_s
    assert s.heading_deg == 0.0
    record(f"jitter of +/-2 px: speed {s.speed_bh_per_s:.3f} bh/s, heading unchanged")

    s = run_track(lambda i: (100 + 20 * min(i, 20), 300), 33)
    assert s.speed_bh_per_s < 0.05, s.speed_bh_per_s
    assert angle_diff_deg(s.heading_deg, 0.0) < 1.0
    record("person stops: speed falls to ~0, heading kept")

    assert angle_diff_deg(350, 10) == 20 and angle_diff_deg(0, 180) == 180
    assert angle_diff_deg(90, 90) == 0 and angle_diff_deg(270, 0) == 90
    assert angle_diff_deg(-90, 270) == 0 and angle_diff_deg(720, 0) == 0
    record("angle_diff_deg wraps correctly")

    store = TrackStore(Settings())
    assert store.update([det(None, 0.0, 100.0, 200.0)]) == []
    bad = PersonDetection(frame_idx=0, t=0.0, track_id=3, box=(10.0, 10.0, 50.0, 10.0),
                          confidence=0.9, keypoints=[])
    nan = PersonDetection(frame_idx=0, t=0.0, track_id=4, box=(10.0, float("nan"), 50.0, 90.0),
                          confidence=0.9, keypoints=[])
    assert store.update([bad, nan]) == []
    record("no track id, zero-height box and NaN box are skipped")

    store = TrackStore(Settings())
    assert len(store.update([det(1, 1.0, 100.0, 200.0)])) == 1
    assert store.update([det(1, 1.0, 110.0, 200.0)]) == []
    assert store.update([det(1, 0.5, 110.0, 200.0)]) == []
    again = store.update([det(1, 1.1, 110.0, 200.0)])
    assert len(again) == 1 and again[0].first_seen == 1.0 and again[0].last_seen == 1.1
    record("repeated or earlier timestamps are ignored")

    store = TrackStore(Settings())
    f0 = store.update([det(1, 0.0, 100.0, 200.0), det(2, 0.0, 300.0, 250.0)])
    f1 = store.update([det(1, 0.1, 110.0, 200.0)])
    f2 = store.update([det(1, 0.2, 120.0, 200.0), det(2, 0.2, 310.0, 250.0)])
    assert [x.track_id for x in f0] == [1, 2] and [x.track_id for x in f1] == [1]
    t2 = [x for x in f2 if x.track_id == 2][0]
    assert t2.first_seen == 0.0 and t2.last_seen == 0.2
    record("two tracks are independent; a track missing for one frame keeps first_seen")

    for bad_settings in (Settings(track_smooth_alpha=0.0), Settings(track_smooth_alpha=1.5),
                         Settings(track_motion_window_s=0.0)):
        try:
            TrackStore(bad_settings)
        except ValueError:
            continue
        raise AssertionError("ValueError not raised for invalid settings")
    record("invalid settings are rejected")

    if os.path.isfile(CLIP):
        meta = load_video_meta(CLIP)
        fp = FrameProcessor(meta, Settings())
        detector = HumanDetector(Settings())
        store = TrackStore(Settings())
        n_states = 0
        ids = set()
        speeds = []
        for n, frame in enumerate(fp.frames()):
            if n >= 30:
                break
            for s in store.update(detector.detect(frame)):
                assert math.isfinite(s.speed_bh_per_s) and s.speed_bh_per_s >= 0
                assert 0.0 <= s.heading_deg < 360.0 and s.body_height > 0
                fx, fy = s.foot_point
                assert -5 <= fx <= meta.width + 5 and -5 <= fy <= meta.height + 5
                n_states += 1
                ids.add(s.track_id)
                if s.last_seen - s.first_seen >= 1.0:
                    speeds.append(s.speed_bh_per_s)
        assert n_states > 0, "no track states on the real clip (not a pass)"
        print(f"     30 processed frames: {n_states} states, {len(ids)} track ids")
        if speeds:
            print(f"     tracks seen >= 1 s: {len(speeds)} states, median speed "
                  f"{np.median(speeds):.2f} bh/s, max {max(speeds):.2f} (information only)")
        record("real clip: states are finite, headings in [0, 360), feet inside the frame")
    else:
        print("SKIP real clip (data/walk_01.mp4 not found)")

    print(f"{len(passed)} checks passed")


if __name__ == "__main__":
    main()
