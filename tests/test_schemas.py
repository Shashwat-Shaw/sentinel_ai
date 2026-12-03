"""Builds one of each record and enum in core/schemas.py.

Run from the repository root with:  python -m tests.test_schemas
"""

from core.schemas import (
    CandidateObject, DecisionState, Event, EventType, ExpectedDirection,
    Keypoint, Observation, ObservationType, PersonDetection, Posture,
    ReviewStatus, SceneConfig, TrackState, VerificationRequest,
    Verification, VerificationSource, VerificationState, VideoMeta, Zone,
    ZoneType,
)


def test_enum_sizes():
    assert len(DecisionState) == 4
    assert len(VerificationState) == 6
    assert len(ReviewStatus) == 3
    assert len(Posture) == 4
    assert len(ZoneType) == 3
    assert len(ObservationType) == 11
    assert len(EventType) == 8
    assert len(VerificationSource) == 2


def test_enums_behave_as_strings():
    assert Posture.LYING == "LYING"
    assert ZoneType.RESTRICTED == "restricted"


def test_build_every_record():
    VideoMeta("a.mp4", 1280, 720, 25.0, 750, 30.0)
    zone = Zone("Z1", "Gate", ZoneType.RESTRICTED, [(0, 0), (100, 0), (100, 100)])
    scene = SceneConfig(1, "a.mp4", 1280, 720, "2026-12-03T10:00:00", zones=[zone])
    assert scene.expected_direction is None and scene.rule_overrides == {}
    ExpectedDirection(90.0, 60.0)
    kps = [Keypoint(float(i), float(i), 0.9) for i in range(17)]
    PersonDetection(1, 0.1, 7, (0.0, 0.0, 10.0, 20.0), 0.9, kps)
    TrackState(7, 0.0, 1.0, (5.0, 20.0), (5.0, 20.0), 20.0, 0.5, 90.0, Posture.STANDING)
    obs = Observation(1, 1, ObservationType.STATIONARY, 7, 8.0, 80, (5.0, 20.0), "dwell_time")
    assert obs.zone_id is None and obs.details == {}
    CandidateObject(1, "knife", 0.4, None, 1.0, 2.0, 2)
    VerificationRequest(1, [1, 2], "model-x", "v1")
    Verification(1, "model-x", "v1", VerificationState.UNAVAILABLE,
                 VerificationSource.LIVE, 0.0, "2026-12-03T10:00:00")
    ev = Event(1, EventType.PERSON_DOWN, DecisionState.MONITORING,
               VerificationState.NOT_REQUIRED, ReviewStatus.UNREVIEWED,
               7, 1.0, 9.0, 1, 3)
    assert ev.suppressed_count == 0 and ev.explanation == []


def test_default_lists_are_not_shared():
    a = Event(1, EventType.PERSON_DOWN, DecisionState.MONITORING,
              VerificationState.NOT_REQUIRED, ReviewStatus.UNREVIEWED,
              7, 1.0, 9.0, 1, 3)
    b = Event(2, EventType.PERSON_DOWN, DecisionState.MONITORING,
              VerificationState.NOT_REQUIRED, ReviewStatus.UNREVIEWED,
              8, 1.0, 9.0, 2, 3)
    a.explanation.append("x")
    assert b.explanation == []


if __name__ == "__main__":
    tests = [f for name, f in sorted(globals().items()) if name.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} tests passed")