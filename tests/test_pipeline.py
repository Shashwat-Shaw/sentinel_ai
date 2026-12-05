"""Tests for core/pipeline.py. Run: python -m tests.test_pipeline"""
import os
import tempfile

import cv2
import numpy as np

from config.settings import Settings
from core.pipeline import PipelineRunner
from core.schemas import PersonDetection
from database.storage import Storage


def make_video(path, n=30, fps=10.0, size=(96, 64)):
    w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
    for i in range(n):
        w.write(np.full((size[1], size[0], 3), i * 5, dtype=np.uint8))
    w.release()


class FakeDetector:
    def __init__(self, fail_at=None):
        self.calls = 0
        self.fail_at = fail_at

    def detect(self, frame):
        self.calls += 1
        if self.fail_at is not None and self.calls == self.fail_at:
            raise RuntimeError("boom")
        x = 10 + frame.idx
        return [
            PersonDetection(frame.idx, frame.t, 1, (x, 10, x + 20, 60), 0.9, []),
            PersonDetection(frame.idx, frame.t, None, (5, 5, 15, 30), 0.5, []),  # no ID: skipped
        ]


def _setup(tmp):
    video = os.path.join(tmp, "v.mp4")
    make_video(video)
    storage = Storage(os.path.join(tmp, "t.sqlite"))
    job_id = storage.create_job("v.mp4")
    return video, storage, job_id


def test_happy_path():
    with tempfile.TemporaryDirectory() as tmp:
        video, storage, job_id = _setup(tmp)
        det = FakeDetector()
        res = PipelineRunner(storage, Settings(), detector=det).run(job_id, video)
        job = storage.get_job(job_id)
        assert job["status"] == "DONE", job
        assert job["progress"] == 1.0
        assert job["pid"] == os.getpid()
        assert job["started_at"] and job["finished_at"]
        assert job["stride"] == res["stride"]
        assert res["frames"] == det.calls and res["frames"] > 0
        pts = storage.get_track_points(job_id)
        assert len(pts) == res["frames"] == res["track_points"]  # one tracked person per frame
        assert {p["track_id"] for p in pts} == {1}
        assert all(p["posture"] == "UNKNOWN" for p in pts)
        assert all(abs(p["box_w"] - 20) < 1e-6 and abs(p["box_h"] - 50) < 1e-6 for p in pts)
        xs = [p["x"] for p in sorted(pts, key=lambda p: p["t"])]
        assert xs == sorted(xs) and xs[-1] > xs[0]
        storage.close()


def test_progress_flush_every_n():
    with tempfile.TemporaryDirectory() as tmp:
        video, storage, job_id = _setup(tmp)
        s = Settings(progress_every_n_frames=7)
        res = PipelineRunner(storage, s, detector=FakeDetector()).run(job_id, video)
        assert len(storage.get_track_points(job_id)) == res["frames"]  # nothing lost between flushes
        storage.close()


def test_detector_failure_marks_failed():
    with tempfile.TemporaryDirectory() as tmp:
        video, storage, job_id = _setup(tmp)
        try:
            PipelineRunner(storage, Settings(), detector=FakeDetector(fail_at=5)).run(job_id, video)
            raise AssertionError("expected RuntimeError")
        except RuntimeError:
            pass
        job = storage.get_job(job_id)
        assert job["status"] == "FAILED" and "boom" in job["error"], job
        assert job["finished_at"]
        storage.close()


def test_missing_video_marks_failed():
    with tempfile.TemporaryDirectory() as tmp:
        storage = Storage(os.path.join(tmp, "t.sqlite"))
        job_id = storage.create_job("nope.mp4")
        try:
            PipelineRunner(storage, Settings(), detector=FakeDetector()).run(
                job_id, os.path.join(tmp, "nope.mp4"))
            raise AssertionError("expected an error")
        except AssertionError:
            raise
        except Exception:
            pass
        job = storage.get_job(job_id)
        assert job["status"] == "FAILED" and job["error"], job
        storage.close()


if __name__ == "__main__":
    tests = [test_happy_path, test_progress_flush_every_n,
             test_detector_failure_marks_failed, test_missing_video_marks_failed]
    for t in tests:
        t()
        print("ok:", t.__name__)
    print(f"{len(tests)} checks passed")
