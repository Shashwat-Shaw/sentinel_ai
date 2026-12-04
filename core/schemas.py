"""Shared record types for Sentinel AI (spec Section 7).

Times are seconds from video start. Coordinates are original-frame pixels.
Standard library only.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class DecisionState(str, Enum):
    ORDINARY = "ORDINARY"
    MONITORING = "MONITORING"
    VERIFICATION_REQUIRED = "VERIFICATION_REQUIRED"
    REVIEW_RECOMMENDED = "REVIEW_RECOMMENDED"


class VerificationState(str, Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    PENDING = "PENDING"
    SUPPORTED = "SUPPORTED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    INCONCLUSIVE = "INCONCLUSIVE"
    UNAVAILABLE = "UNAVAILABLE"


class ReviewStatus(str, Enum):
    UNREVIEWED = "UNREVIEWED"
    CONFIRMED_BY_OPERATOR = "CONFIRMED_BY_OPERATOR"
    DISMISSED_BY_OPERATOR = "DISMISSED_BY_OPERATOR"

class VerificationSource(str, Enum):
    LIVE = "live"
    CACHE = "cache"


class Posture(str, Enum):
    STANDING = "STANDING"
    SITTING = "SITTING"
    LYING = "LYING"
    UNKNOWN = "UNKNOWN"

class ZoneType(str, Enum):
    RESTRICTED = "restricted"
    MONITOR = "monitor"
    IGNORED = "ignored"

class ObservationType(str, Enum):
    ZONE_ENTER = "ZONE_ENTER"
    ZONE_EXIT = "ZONE_EXIT"
    ZONE_DWELL = "ZONE_DWELL"
    STATIONARY = "STATIONARY"
    POSTURE_CHANGE = "POSTURE_CHANGE"
    RUNNING = "RUNNING"
    FALL_CANDIDATE = "FALL_CANDIDATE"
    COUNTER_FLOW = "COUNTER_FLOW"
    PACING = "PACING"
    REPEATED_ZONE_VISIT = "REPEATED_ZONE_VISIT"
    CANDIDATE_OBJECT = "CANDIDATE_OBJECT"

class EventType(str, Enum):
    ZONE_INTRUSION = "ZONE_INTRUSION"
    RESTRICTED_ZONE_LOITERING = "RESTRICTED_ZONE_LOITERING"
    REPEATED_ZONE_APPROACH = "REPEATED_ZONE_APPROACH"
    PERSON_DOWN = "PERSON_DOWN"
    COUNTER_FLOW_MOVEMENT = "COUNTER_FLOW_MOVEMENT"
    PACING_BEHAVIOUR = "PACING_BEHAVIOUR"
    RUNNING_EVENT = "RUNNING_EVENT"
    CANDIDATE_OBJECT_EVENT = "CANDIDATE_OBJECT_EVENT"

@dataclass
class VideoMeta:
    path: str
    width: int
    height: int
    fps: float
    frame_count: int
    duration_s: float


@dataclass
class Zone:
    id: str
    name: str
    type: ZoneType
    polygon: list[tuple[float, float]]  # original-frame pixels


@dataclass
class ExpectedDirection:
    angle_deg: float
    tolerance_deg: float


@dataclass
class SceneConfig:
    schema_version: int
    video_name: str
    frame_width: int
    frame_height: int
    created_at: str  # ISO 8601 text, e.g. "2026-12-03T10:00:00"
    zones: list[Zone] = field(default_factory=list)
    expected_direction: Optional[ExpectedDirection] = None
    rule_overrides: dict[str, float] = field(default_factory=dict)

@dataclass
class Keypoint:
    x: float
    y: float
    confidence: float


@dataclass
class PersonDetection:
    frame_idx: int
    t: float  # seconds from video start
    track_id: Optional[int]  # None if the tracker has not assigned an ID
    box: tuple[float, float, float, float]  # (x1, y1, x2, y2), original-frame pixels
    confidence: float
    keypoints: list[Keypoint]  # 17 COCO keypoints, in COCO order


@dataclass
class TrackState:
    track_id: int
    first_seen: float
    last_seen: float
    foot_point: tuple[float, float]  # bottom centre of the box
    smoothed_foot_point: tuple[float, float]
    body_height: float  # pixels; used to normalise speed and distance
    speed_bh_per_s: float  # body heights per second
    heading_deg: float
    posture: Posture
    in_zones: list[str] = field(default_factory=list)  # ids of zones containing the foot point

@dataclass
class Observation:
    id: int
    job_id: int
    type: ObservationType
    track_id: Optional[int]  # None for an unassociated candidate object
    t: float  # seconds from video start
    frame_idx: int
    position: tuple[float, float]  # original-frame pixels
    source_module: str
    t_end: Optional[float] = None
    zone_id: Optional[str] = None
    confidence: Optional[float] = None
    details: dict[str, Any] = field(default_factory=dict)
    evidence_ids: list[int] = field(default_factory=list)


@dataclass
class CandidateObject:
    id: int
    class_name: str
    best_confidence: float
    track_id: Optional[int]  # None if no person is linked
    first_t: float
    last_t: float
    hit_count: int
    evidence_ids: list[int] = field(default_factory=list)

@dataclass
class VerificationRequest:
    candidate_id: int
    evidence_ids: list[int]
    model_name: str
    prompt_version: str


@dataclass
class Verification:
    candidate_id: int
    model_name: str
    prompt_version: str
    status: VerificationState  # the verdict, computed in code
    source: VerificationSource
    latency_s: float
    attempted_at: str  # ISO 8601 text
    raw_response: Optional[str] = None
    parsed_assessment: Optional[dict[str, Any]] = None
    error_reason: Optional[str] = None

@dataclass
class Event:
    id: int
    event_type: EventType
    state: DecisionState
    verification_state: VerificationState
    review_status: ReviewStatus
    track_id: Optional[int]  # None for an unassociated candidate
    t_start: float
    t_end: float
    correlation_group_id: int
    severity_rank: int  # used only to sort events in the dashboard
    zone_id: Optional[str] = None
    contributing_observation_ids: list[int] = field(default_factory=list)
    explanation: list[str] = field(default_factory=list)  # ordered reasons
    suppressed_count: int = 0

import numpy as np  # needed for FrameContext (spec 5.1)


@dataclass
class FrameContext:
    idx: int
    t: float
    image: np.ndarray      # processing image (possibly resized)
    scale: float           # processing size / original size; original coord = processing coord / scale
    original: np.ndarray   # original frame
