"""Pipeline (spec 5, 6.1): owns the per-frame loop. No model code, no UI code.

Step 21 scope: VideoLoader -> FrameProcessor -> HumanDetector -> TrackStore ->
track_points in SQLite, with job status and progress.
Not yet: analysers, BEIE, objects, annotated video, cancel flag.
"""
import os

from config.settings import Settings
from detection.person_tracker import TrackStore
from video.frame_processor import FrameProcessor
from video.video_loader import load_video_meta


class PipelineRunner:
    """One instance per job. `detector` can be injected (tests); otherwise a
    HumanDetector is created inside run() (one per job, as its tracker keeps state)."""

    def __init__(self, storage, settings: Settings = None, detector=None):
        self.storage = storage
        self.settings = settings or Settings()
        self.detector = detector

    def run(self, job_id: int, video_path: str) -> dict:
        st = self.storage
        s = self.settings
        st.set_pid(job_id, os.getpid())
        st.set_status(job_id, "RUNNING")
        try:
            meta = load_video_meta(video_path)
            fp = FrameProcessor(meta, s)
            st.set_run_info(job_id, fp.stride, fp.output_fps)

            detector = self.detector
            if detector is None:
                from detection.human_detector import HumanDetector  # lazy: heavy import
                detector = HumanDetector(s)
            tracks = TrackStore(s)

            rows = []
            frames_done = 0
            points_written = 0
            every = max(1, int(s.progress_every_n_frames))

            for frame in fp.frames():
                dets = detector.detect(frame)
                states = tracks.update(dets)
                box_by_id = {d.track_id: d.box for d in dets if d.track_id is not None}
                for ts in states:
                    x1, y1, x2, y2 = box_by_id[ts.track_id]
                    rows.append((ts.track_id, frame.t,
                                 ts.smoothed_foot_point[0], ts.smoothed_foot_point[1],
                                 x2 - x1, y2 - y1, ts.posture.value))
                frames_done += 1
                if frames_done % every == 0:
                    points_written += st.add_track_points(job_id, rows)
                    rows = []
                    if meta.frame_count > 0:
                        st.update_progress(job_id, (frame.idx + 1) / meta.frame_count)

            points_written += st.add_track_points(job_id, rows)
            st.update_progress(job_id, 1.0)
            st.set_status(job_id, "DONE")
            return {"frames": frames_done, "track_points": points_written,
                    "stride": fp.stride, "output_fps": fp.output_fps}
        except Exception as e:
            st.set_status(job_id, "FAILED", error=f"{type(e).__name__}: {e}")
            raise
