"""Typed settings. Values marked initial are starting points, tuned by experiment (spec 18)."""
from dataclasses import dataclass


@dataclass
class Settings:
    # Target processing rate for pose + tracking (initial 10 FPS, spec 5.1).
    target_fps: float = 10.0
    # Longest side of the processing image in pixels (initial 640). 0 disables resizing.
    processing_max_side: int = 640
    # Human detection and tracking (all initial values).
    pose_model_path: str = "models/yolo26n-pose.pt"
    pose_imgsz: int = 640
    pose_conf: float = 0.25
    tracker: str = "bytetrack.yaml"
    # TrackStore (all initial values).
    # Weight of the newest sample in the exponential moving average, in (0, 1].
    track_smooth_alpha: float = 0.5
    # Window over which speed and heading are measured, in video seconds.
    track_motion_window_s: float = 0.5
    # Below this movement over the window (in body heights), heading keeps its old value.
    heading_min_move_bh: float = 0.05
    # Storage (initial values). Paths are relative to the repository root.
    data_dir: str = "data"
    db_path: str = "data/db/sentinel.sqlite"
    # Pipeline (initial value). Progress and track points are written every N processed frames.
    progress_every_n_frames: int = 10
    # Annotated video (initial values, spec 5.1 Finalise, D15).
    write_annotated_video: bool = True
    h264_crf: int = 23          # lower = better quality, bigger file
    h264_preset: str = "veryfast"
    reencode_timeout_s: int = 300
