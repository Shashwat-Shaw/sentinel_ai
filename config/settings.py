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
