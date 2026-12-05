"""Tests for core/pipeline.py and video/annotator.py (the annotator is only used
through the pipeline, so its checks live here). Run: python -m tests.test_pipeline"""
import os
import subprocess
import tempfile

import cv2
import imageio_ffmpeg
import numpy as np

import core.pipeline as pipeline_mod
from config.settings import Settings
from core.pipeline import PipelineRunner
from core.schemas import PersonDetection
from database.storage import Storage
from video.annotator import AnnotatedVideoWriter, AnnotatorError, reencode_h264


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


def _settings(tmp=None, **kw):
    """Annotated video is off unless a test asks for it, so old tests write no files."""
    kw.setdefault("write_annotated_video", False)
    if tmp is not None:
        kw["data_dir"] = tmp
    return Settings(**kw)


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
        res = PipelineRunner(storage, _settings(), detector=det).run(job_id, video)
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
        s = _settings(progress_every_n_frames=7)
        res = PipelineRunner(storage, s, detector=FakeDetector()).run(job_id, video)
        assert len(storage.get_track_points(job_id)) == res["frames"]  # nothing lost between flushes
        storage.close()


def test_detector_failure_marks_failed():
    with tempfile.TemporaryDirectory() as tmp:
        video, storage, job_id = _setup(tmp)
        try:
            PipelineRunner(storage, _settings(), detector=FakeDetector(fail_at=5)).run(job_id, video)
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
            PipelineRunner(storage, _settings(), detector=FakeDetector()).run(
                job_id, os.path.join(tmp, "nope.mp4"))
            raise AssertionError("expected an error")
        except AssertionError:
            raise
        except Exception:
            pass
        job = storage.get_job(job_id)
        assert job["status"] == "FAILED" and job["error"], job
        storage.close()


def test_annotator_roundtrip():
    """Writer + re-encode: file exists, 20 frames, 10 FPS, H.264, input frame untouched."""
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "raw.mp4")
        out = os.path.join(tmp, "out.mp4")
        w = AnnotatedVideoWriter(raw, 10.0)
        try:
            for i in range(20):
                img = np.full((64, 96, 3), i * 10, dtype=np.uint8)
                before = img.copy()
                dets = [PersonDetection(i, i / 10, 3, (10, 10, 40, 60), 0.9, []),
                        PersonDetection(i, i / 10, None, (50, 10, 70, 40), 0.5, [])]
                w.write(img, dets)
                assert np.array_equal(img, before), "write() must not modify the input frame"
        finally:
            w.close()
        assert w.frames_written == 20
        reencode_h264(raw, out, Settings())
        assert os.path.getsize(out) > 0
        cap = cv2.VideoCapture(out)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        cap.release()
        assert n == 20, n
        assert abs(fps - 10.0) < 0.01, fps
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        info = subprocess.run([exe, "-i", out], capture_output=True, text=True).stderr
        assert "Video: h264" in info, info


def test_reencode_bad_input_raises():
    with tempfile.TemporaryDirectory() as tmp:
        try:
            reencode_h264(os.path.join(tmp, "missing.mp4"), os.path.join(tmp, "o.mp4"), Settings())
            raise AssertionError("expected AnnotatorError")
        except AnnotatorError:
            pass


def test_pipeline_writes_annotated_video():
    with tempfile.TemporaryDirectory() as tmp:
        video, storage, job_id = _setup(tmp)
        s = _settings(tmp, write_annotated_video=True)
        res = PipelineRunner(storage, s, detector=FakeDetector()).run(job_id, video)
        job = storage.get_job(job_id)
        assert job["status"] == "DONE" and not job["error"], job
        assert res["warning"] is None
        assert res["annotated_path"] and os.path.getsize(res["annotated_path"]) > 0
        assert not os.path.exists(os.path.join(tmp, "outputs", str(job_id), "raw.mp4"))
        storage.close()


def test_reencode_failure_is_done_with_warning():
    with tempfile.TemporaryDirectory() as tmp:
        video, storage, job_id = _setup(tmp)
        s = _settings(tmp, write_annotated_video=True)

        def broken(raw, out, settings):
            raise AnnotatorError("simulated failure")

        original = pipeline_mod.reencode_h264
        pipeline_mod.reencode_h264 = broken
        try:
            res = PipelineRunner(storage, s, detector=FakeDetector()).run(job_id, video)
        finally:
            pipeline_mod.reencode_h264 = original
        job = storage.get_job(job_id)
        assert job["status"] == "DONE", job
        assert job["error"].startswith("WARNING:") and "simulated failure" in job["error"], job
        assert res["annotated_path"] is None
        assert os.path.exists(os.path.join(tmp, "outputs", str(job_id), "raw.mp4"))  # raw kept
        assert len(storage.get_track_points(job_id)) == res["track_points"] > 0
        storage.close()


class CancellingDetector(FakeDetector):
    """Requests a cancel from inside detect(), like the dashboard would from outside."""

    def __init__(self, storage, job_id, cancel_at):
        super().__init__()
        self.storage, self.job_id, self.cancel_at = storage, job_id, cancel_at

    def detect(self, frame):
        if self.calls + 1 == self.cancel_at:
            self.storage.request_cancel(self.job_id)
        return super().detect(frame)


def test_cancel_stops_job_and_cleans_up():
    with tempfile.TemporaryDirectory() as tmp:
        video, storage, job_id = _setup(tmp)
        s = _settings(tmp, write_annotated_video=True, progress_every_n_frames=5)
        det = CancellingDetector(storage, job_id, cancel_at=7)
        res = PipelineRunner(storage, s, detector=det).run(job_id, video)
        job = storage.get_job(job_id)
        out_dir = os.path.join(tmp, "outputs", str(job_id))
        assert res["cancelled"] is True, res
        assert job["status"] == "CANCELLED", job
        assert job["error"] is None, job
        assert job["finished_at"], job
        assert 0 < res["frames"] < 30 and res["frames"] % 5 == 0, res
        assert res["annotated_path"] is None and res["warning"] is None, res
        assert not os.path.exists(os.path.join(out_dir, "raw.mp4"))
        assert not os.path.exists(os.path.join(out_dir, "annotated.mp4"))
        assert len(storage.get_track_points(job_id)) == res["track_points"] > 0
        storage.close()


def test_main_analyze_input_errors():
    import main as main_mod
    with tempfile.TemporaryDirectory() as tmp:
        s = _settings(tmp, db_path=os.path.join(tmp, "m.sqlite"))
        job = {"id": 3, "video_name": "a.mp4"}
        expected = os.path.join(tmp, "videos", "3", "a.mp4")
        assert main_mod.video_path_for(s, job) == expected
        assert main_mod.analyze(999, s) == 2  # unknown job
        with Storage(s.db_path) as st:
            jid = st.create_job("missing.mp4")
        assert main_mod.analyze(jid, s) == 2  # video file not found
        with Storage(s.db_path) as st:
            j = st.get_job(jid)
        assert j["status"] == "FAILED" and "video file not found" in j["error"], j


if __name__ == "__main__":
    tests = [test_happy_path, test_progress_flush_every_n,
             test_detector_failure_marks_failed, test_missing_video_marks_failed,
             test_annotator_roundtrip, test_reencode_bad_input_raises,
             test_pipeline_writes_annotated_video, test_reencode_failure_is_done_with_warning,
             test_cancel_stops_job_and_cleans_up, test_main_analyze_input_errors]
    for t in tests:
        t()
        print("ok:", t.__name__)
    print(f"{len(tests)} checks passed")
