"""TrackStore: per-track history, smoothing, speed and heading (spec 5.1, 6.1).
It does not run tracking; it consumes PersonDetection records.

Heading convention (image coordinates), degrees in [0, 360):
  0 = right (+x), 90 = down (+y), 180 = left, 270 = up.
Heading is only meaningful when speed is clearly above zero. A new track starts at 0.0,
and a nearly still track keeps its previous heading.
"""
import math
from collections import deque

from config.settings import Settings
from core.schemas import PersonDetection, Posture, TrackState

_EPS = 1e-6


def normalize_angle_deg(a: float) -> float:
    a = a % 360.0
    return 0.0 if a >= 360.0 else a


def angle_diff_deg(a: float, b: float) -> float:
    """Smallest difference between two angles, in [0, 180]."""
    d = abs(normalize_angle_deg(a) - normalize_angle_deg(b))
    return 360.0 - d if d > 180.0 else d


class _Track:
    __slots__ = ("first_seen", "last_seen", "foot", "height", "window", "heading")

    def __init__(self, t, foot, height):
        self.first_seen = t
        self.last_seen = t
        self.foot = foot            # smoothed foot point
        self.height = height        # smoothed body height (pixels)
        self.window = deque()       # (t, smoothed x, smoothed y)
        self.heading = 0.0


class TrackStore:
    """Use one instance per job."""

    def __init__(self, settings: Settings = None):
        self.settings = settings or Settings()
        if not (0.0 < self.settings.track_smooth_alpha <= 1.0):
            raise ValueError("track_smooth_alpha must be in (0, 1]")
        if self.settings.track_motion_window_s <= 0:
            raise ValueError("track_motion_window_s must be positive")
        self._tracks = {}

    def update(self, detections):
        """Process the detections of one processed frame. Returns a TrackState for every
        track updated in this frame."""
        s = self.settings
        a = s.track_smooth_alpha
        states = []
        for det in detections:
            if det.track_id is None:
                continue
            x1, y1, x2, y2 = det.box
            if not all(math.isfinite(v) for v in det.box) or y2 <= y1:
                continue
            fx, fy = (x1 + x2) / 2.0, y2
            height = y2 - y1

            tr = self._tracks.get(det.track_id)
            if tr is None:
                tr = _Track(det.t, (fx, fy), height)
                self._tracks[det.track_id] = tr
            else:
                if det.t <= tr.last_seen:
                    continue
                tr.foot = (a * fx + (1 - a) * tr.foot[0], a * fy + (1 - a) * tr.foot[1])
                tr.height = a * height + (1 - a) * tr.height
                tr.last_seen = det.t

            tr.window.append((det.t, tr.foot[0], tr.foot[1]))
            while len(tr.window) > 1 and tr.window[0][0] < det.t - s.track_motion_window_s - _EPS:
                tr.window.popleft()

            t_old, x_old, y_old = tr.window[0]
            t_new, x_new, y_new = tr.window[-1]
            dt = t_new - t_old
            speed = 0.0
            if dt > 0:
                dx, dy = x_new - x_old, y_new - y_old
                dist = math.hypot(dx, dy)
                speed = dist / dt / tr.height
                if dist >= s.heading_min_move_bh * tr.height:
                    tr.heading = normalize_angle_deg(math.degrees(math.atan2(dy, dx)))

            states.append(TrackState(
                track_id=det.track_id,
                first_seen=tr.first_seen,
                last_seen=tr.last_seen,
                foot_point=(fx, fy),
                smoothed_foot_point=tr.foot,
                body_height=tr.height,
                speed_bh_per_s=speed,
                heading_deg=tr.heading,
                posture=Posture.UNKNOWN,   # posture analyser comes in Week 3
            ))
        return states
