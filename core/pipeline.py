"""Pipeline (spec 5, 6.1): owns the per-frame loop. No model code, no UI code.

Scope: VideoLoader -> FrameProcessor -> HumanDetector -> TrackStore ->
track_points in SQLite, job status and progress, annotated H.264 video.
Cancel: the flag in jobs.cancel_requested is read at each flush point; on cancel
the run stops, the raw video is deleted and the status becomes CANCELLED.
Not yet: analysers, BEIE, objects.

Annotated video problems never fail the job: it ends DONE and a message starting
with "WARNING:" is stored in jobs.error (decision of 5 December 2026).
"""
import os

from config.settings import Settings
from detection.person_tracker import TrackStore
from video.annotator import AnnotatedVideoWriter, AnnotatorError, reencode_h264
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

            writer = None
            raw_path = out_path = None
            warning = None
            if s.write_annotated_video:
                out_dir = os.path.join(s.data_dir, "outputs", str(job_id))
                raw_path = os.path.join(out_dir, "raw.mp4")
                out_path = os.path.join(out_dir, "annotated.mp4")
                writer = AnnotatedVideoWriter(raw_path, fp.output_fps)

            rows = []
            frames_done = 0
            points_written = 0
            cancelled = False
            every = max(1, int(s.progress_every_n_frames))

            try:
                for frame in fp.frames():
                    dets = detector.detect(frame)
                    states = tracks.update(dets)
                    if writer is not None:
                        try:
                            writer.write(frame.original, dets)
                        except AnnotatorError as e:
                            warning = f"WARNING: annotated video failed: {e}"
                            writer.close()
                            writer = None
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
                        if st.is_cancel_requested(job_id):
                            cancelled = True
                            break
            finally:
                if writer is not None:
                    writer.close()

            if cancelled:
                # Rows were flushed just before the check. A half video is of no use.
                if raw_path is not None and os.path.exists(raw_path):
                    os.remove(raw_path)
                st.set_status(job_id, "CANCELLED")
                return {"frames": frames_done, "track_points": points_written,
                        "stride": fp.stride, "output_fps": fp.output_fps,
                        "annotated_path": None, "warning": None,
                        "cancelled": True}

            points_written += st.add_track_points(job_id, rows)
            st.update_progress(job_id, 1.0)

            annotated_path = None
            if writer is not None and writer.frames_written > 0:
                try:
                    reencode_h264(raw_path, out_path, s)
                    os.remove(raw_path)
                    annotated_path = out_path
                except AnnotatorError as e:
                    warning = f"WARNING: annotated video failed: {e}"  # raw file is kept

            st.set_status(job_id, "DONE", error=warning)
            return {"frames": frames_done, "track_points": points_written,
                    "stride": fp.stride, "output_fps": fp.output_fps,
                    "annotated_path": annotated_path, "warning": warning,
                    "cancelled": False}
        except Exception as e:
            st.set_status(job_id, "FAILED", error=f"{type(e).__name__}: {e}")
            raise
