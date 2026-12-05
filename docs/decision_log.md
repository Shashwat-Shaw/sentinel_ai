# Sentinel AI: Decision Log

Scope: architectural and scope questions only. Measured results go in
docs/experiment_log.md. Decisions D1 to D20 are in Section 2.1 of the
specification and are not repeated here. The amendments below are merged into
Specification v1.1 (Section 2.4).

Status values: Open / Decided / Experiment Required.
Last updated: 2026-12-05

## Index

| ID | Short title | Status | Date resolved | Remaining work |
| --- | --- | --- | --- | --- |
| D5 | REPEATED_ZONE_VISIT stays in Core | Decided | 2026-11-21 | none |
| OI-01 | S1 wording: incident group | Decided | 2026-12-01 | optional group count in Week 11 |
| OI-02 | Person down: lying persistence rule | Decided | 2026-12-01 | verify on clips in Week 4; measure false reviews |
| OI-03 | Version A alert definition | Decided | 2026-12-01 | write type-to-event mapping table before Week 10 |
| OI-04 | Knife only for version 1 | Decided | 2026-12-01 | confirm knife class exists in model names (Week 1) |
| OI-05 | Candidates with no track | Decided (direction) | 2026-12-01 | finalise prompt wording, Weeks 6 to 7 |
| OI-06 | Catalogue gaps in 9.3 | Decided | 2026-12-01 | implement in rules.py before Week 5 |
| OI-07 | Dev environment if Codespaces quota runs out | Decided (dormant) | 2026-12-01 | none unless quota runs out again |
| OI-08 | Posture method: rules vs pretrained classifier | Experiment Required | n/a | Week 3 posture check (EX-09) |
| IM-01 | schemas.py implementation choices | Decided | 2026-12-03 | see entry |
| IM-02 | Footage from online sources, no protocol | Decided | 2026-12-03 | see entry |
| IM-03 | FrameContext, Settings and frame_processor implementation... | Decided | 2026-12-04 | see entry |
| IM-04 | human_detector implementation choices | Decided | 2026-12-04 | see entry |
| IM-05 | TrackStore and heading convention | Decided | 2026-12-04 | see entry |
| IM-06 | Storage, pipeline, annotator, cancel flag and main.py imp... | Decided | 2026-12-05 | see entry |

## Decisions

### D5: REPEATED_ZONE_VISIT
- **Status:** Decided. **Date resolved:** 2026-11-21.
- **Decision:** Stays in Core as re-entry counting (initial K 3 within 60 s). BEIE
  uses it as contextual evidence.

### OI-01: S1 wording
- **Question:** S1 said BEIE produces "one correlated event", but the catalogue
  creates separate events joined by correlation_group_id.
- **Status:** Decided.
- **Options:** (a) one incident group containing several related events;
  (b) a later event supersedes the open one; (c) keep the catalogue, reword S1 only.
- **Final decision and rationale:** (a). S1 now reads "one correlated incident
  group containing the related events". This matches how BEIE already works
  (spec 9.2), so no engine change is needed. The alert unit for Versions B and C
  is the event (spec 13.4); groups are shown in the dashboard only, with an
  optional per-clip count of distinct correlation_group_id values.
- **Developer preference recorded:** group wording (2026-12-01). Unit-of-count
  choice delegated to "simplest to implement".
- **Date resolved:** 2026-12-01
- **Linked experiments:** none

### OI-02: Person down
- **Question:** S3 depended on falling, which is Limited and may fail its Week 4
  check. Under the old catalogue, LYING without a fall candidate only reached
  MONITORING.
- **Status:** Decided.
- **Options:** (a) fall kept if it passes, otherwise lying only; (b) tune the fall
  rule first; (c) drop S3 from the protected list.
- **Final decision and rationale:** One unified rule. A stable LYING posture opens
  PERSON_DOWN at MONITORING. If LYING persists for down_persist_s (initial 8 s) it
  becomes REVIEW_RECOMMENDED, whether or not a fall was detected. A FALL_CANDIDATE
  only adds an explanation line, and a fall candidate with no stable LYING after
  it opens no event. "Fall detection" may be claimed only if the Week 4 fall check
  passes; otherwise the system is described as detecting "a person lying still for
  a long time". Chosen because it is one rule with no mode switch to test, and S3
  keeps a basis even if falling fails.
- **Known cost:** a person deliberately lying on a bench or grass will trigger a
  review. The evaluation must report how often.
- **Date resolved:** 2026-12-01
- **Linked experiments:** EX-06 (fall window vs posture stability)

### OI-03: Version A definition
- **Question:** "Every trigger observation is its own alert" did not say whether
  corroborators count, nor how observation types map to reference event types.
- **Status:** Decided.
- **Options:** (a) trigger observations only; (b) all except POSTURE_CHANGE;
  (c) all observation types.
- **Final decision and rationale:** Version A counts every observation whose type is
  on a fixed list: ZONE_ENTER (restricted zone), ZONE_DWELL, REPEATED_ZONE_VISIT,
  FALL_CANDIDATE, COUNTER_FLOW, PACING, RUNNING, CANDIDATE_OBJECT, STATIONARY (only
  when zone_id is a restricted zone), and POSTURE_CHANGE (only when the new posture
  is LYING). ZONE_EXIT and all other POSTURE_CHANGE are not counted. The list is
  frozen before tuning and never changed after seeing results. Chosen as the
  simplest definition that is still a fair baseline: the LYING condition keeps the
  OI-02 scenario from having no raw alert, and the restricted-zone condition on
  STATIONARY stops Version A from flooding. A stricter "A" report was dropped to
  save work.
- **Remaining work:** write one small table mapping each observation type to a
  reference-annotation event type, before Week 10.
- **Date resolved:** 2026-12-01
- **Linked experiments:** none

### OI-04: Target class
- **Question:** The target class is configurable but the Gemini schema and verdict
  rule are knife-specific.
- **Status:** Decided.
- **Options:** (a) knife only in v1; (b) generic schema; (c) per-class schema.
- **Final decision and rationale:** (a). Other objects are not simple: the standard
  COCO detector is believed to have no firearm class (to be confirmed in Week 1),
  and other objects would need a new schema, verdict rule, clips and evaluation.
  Other classes wait until after Gate G4, by discussion. The class name still lives
  in settings. Developer wording: knife only if simple, other objects only if simple.
  Other objects are not simple, so knife only.
- **Remaining work:** confirm the knife class name in the model's class list
  (Week 1). If Gate G1 fails, revisit this entry.
- **Date resolved:** 2026-12-01
- **Linked experiments:** EX-01, EX-07

### OI-05: Candidates with no track
- **Question:** Evidence is a person-region crop, but an unassociated candidate has
  no person; the 9.4 INCONCLUSIVE rule needs a zone check.
- **Status:** Decided (direction).
- **Options:** crop around object / skip verification / wider region; zone check in
  BEIE / new CandidateObject field.
- **Final decision and rationale:** Crop around the object box with a generous margin
  and word the prompt "region" for such cases. The pipeline fills the existing
  optional Observation.zone_id using spatial_zones when it creates the candidate
  observation; BEIE only reads it. No data-contract change, and BEIE stays free of
  geometry.
- **Remaining work:** finalise prompt wording (Week 7); verify on staged clips
  (Week 6).
- **Date resolved:** 2026-12-01
- **Linked experiments:** Week 6 association check

### OI-06: Catalogue gaps in Section 9.3
- **Status:** Decided.
- **Final decision and rationale:**
  (a) Severity for COUNTER_FLOW and PACING: 1 at MONITORING, 2 at
  REVIEW_RECOMMENDED. Used only for dashboard sorting.
  (b) PERSON_DOWN trigger is "posture stable at LYING" (see OI-02).
  (c) REPEATED_ZONE_APPROACH corroboration cell reads "none needed; the state
  depends on the zone type" (restricted: REVIEW_RECOMMENDED, monitored: MONITORING).
- **Date resolved:** 2026-12-01
- **Linked experiments:** none

### OI-07: Development environment if the quota runs out
- **Status:** Decided (dormant). The free Codespaces quota ran out once in
  November 2026 and is available again. No action now.
- **Options:** wait for reset / work locally / paid usage with a cap /
  temporary vscode.dev and Colab.
- **Final decision and rationale:** Codespaces remains primary. Revisit only if the
  quota runs out again. Speed numbers measured on another machine must not be
  compared with Codespaces numbers. Creating a second free GitHub account for extra
  quota is not recommended (possible Terms of Service issue, unverified; risk to the
  repository).
- **Date resolved:** 2026-12-01
- **Linked experiments:** EX-03

### OI-08: Posture method
- **Question:** Are the rule-based posture classes in spec 8.1 good enough,
  especially sitting versus standing from a single 2D view?
- **Status:** Experiment Required. **Deadline:** Week 3.
- **Options:** (a) spec rules as written; (b) tuned rules; (c) a pretrained posture
  classifier (needs a licence check and a logged spec change).
- **Plan:** build (a); hand-label a sample of frames from every clip type; count
  errors per posture; write the acceptance criteria before looking at results.
  LYING is the posture S3 depends on and is expected to be the easiest. No model is
  trained for posture; YOLO26-pose supplies keypoints and posture.py applies rules.
- **Final decision and rationale:** None yet
- **Date resolved:** n/a
- **Linked experiments:** EX-09
### IM-01: schemas.py implementation choices
- **Status:** Decided (implementation choices; no field removed or renamed).
- **Date resolved:** 2026-12-03
- **Choices:** Added enums for values the spec lists as fixed sets: ZoneType,
  ObservationType, EventType, VerificationSource. Named the zone and
  expected-direction parts of SceneConfig as Zone and ExpectedDirection, and
  the keypoint as Keypoint. Split "VerificationRequest / Verification" into
  two records. In every record, optional fields were moved to the end, because
  dataclasses need defaults last. Timestamps (created_at, attempted_at) are
  ISO 8601 text. rule_overrides is dict[str, float]. No id field on
  Verification.
- **Rationale:** typo safety, direct storage to SQLite and JSON, and readable
  code. The union of fields still matches Section 7.
- **Remaining work:** revisit id fields when writing storage.py (Week 1);
  stricter type for parsed_assessment in Week 7; fix the heading_deg angle
  convention when writing movement.py (Week 4).
### IM-02: Footage from online sources, no protocol
- **Status:** Decided (developer, 2026-12-03).
- **Decision:** Footage comes from online sources, not own filming. No footage
  protocol, no consent notes, no sources file. The developer states the
  university allows this; the project is a classroom demo.
- **Effect on the spec:** deviates from spec 13.2 (own footage, consenting
  participants). The spec text is not amended.
- **Remaining cost:** Gate G1 and Category C need knife and lookalike clips,
  which may be hard to find online. Gemini free-tier terms still apply to any
  crops sent to Gemini.
- **Linked experiments:** EX-07

### IM-03: FrameContext, Settings and frame_processor implementation choices
- **Status:** Decided (implementation choices; no spec field changed).
- **Date resolved:** 2026-12-04
- **Choices:** FrameContext (spec 5.1) is defined in core/schemas.py, since spec 6.1 makes that the only place record types are defined. Fields: idx, t, image, scale, original. scale is processing size divided by original size, so an original-frame coordinate is the processing coordinate divided by scale. config/settings.py starts as a plain dataclass (pydantic is not installed) with target_fps 10.0 and processing_max_side 640; both are initial values, not decisions (spec 18). Stride is max(1, round(video_fps / target_fps)). Resize only shrinks and uses INTER_AREA. Timestamps use the decoder POS_MSEC when finite and strictly increasing, otherwise idx / fps.
- **Rationale:** one home for shared types; thresholds in settings (rule 6); timestamps follow spec 5.1.
- **Remaining work:** processing_max_side and stride to be settled by the vertical slice and a pose-quality check at smaller sizes (EX-03, EX-04). POS_MSEC checked on one clip only.
- **Linked experiments:** EX-03, EX-04

### IM-04: human_detector implementation choices
- **Status:** Decided (implementation choices; no spec field changed).
- **Date resolved:** 2026-12-04
- **Choices:** detection/human_detector.py calls model.track(frame.image, persist=True) once per processed frame (spec D10). results_to_detections() is a pure function that divides box and keypoint x and y by FrameContext.scale to return original-frame pixels; confidences are not scaled. track_id is None when the tracker gives no ID. Settings gained pose_model_path, pose_imgsz 640, pose_conf 0.25 and tracker bytetrack.yaml. All four are initial values, not decisions (spec 18). One HumanDetector instance per job, because tracker state persists inside the model.
- **Rationale:** a pure conversion function lets the scaling be tested exactly without a model. Thresholds stay in settings (rule 10).
- **Checks done:** unit tests pass (4 checks). On 8 processed frames of walk_01.mp4 at stride 3: 92 detections, all with a track id. Visual check on one processed frame (number 10), boxes and keypoints drawn on the original frame: developer reported all boxes tight on people.
- **Remaining work:** the tracker buffer is the library default, not scaled to the stride (spec 5.1); settle in EX-04. Tracking quality at stride 3 is untested. One frame was checked by eye, so missed people elsewhere are unknown.
- **Linked experiments:** EX-04

### IM-05: TrackStore and heading convention
- **Status:** Decided (implementation choices; no spec field changed).
- **Date resolved:** 2026-12-04
- **Choices:** heading_deg uses image coordinates in degrees from 0 up to (not including) 360: 0 = right, 90 = down, 180 = left, 270 = up (atan2 of dy and dx, y grows downward). This settles the heading_deg item left open in IM-01. Foot point is the bottom centre of the box. Positions and body height are smoothed with an exponential moving average. Speed (body heights per second) and heading are measured from the oldest to the newest smoothed position inside a short window. When movement over the window is below a small fraction of body height, heading keeps its previous value; a new track starts at heading 0.0, so heading is meaningful only when speed is clearly above zero. posture is UNKNOWN and in_zones is empty until the posture and zone modules exist. Detections with no track id, a non-finite or zero-height box, or a time not later than the track's last update are skipped. Settings gained track_smooth_alpha 0.5, track_motion_window_s 0.5 and heading_min_move_bh 0.05, all initial values, not decisions (spec 18). angle_diff_deg() added for the later counter-flow rule.
- **Rationale:** image coordinates match the coordinates zones and the expected direction will use, and need no sign flip. Windowed measurement avoids jitter dominating frame-to-frame differences.
- **Checks done:** 13 unit checks pass on synthetic trajectories. On 30 processed frames of walk_01.mp4: 353 track states, 23 track ids, values finite, headings in range.
- **Remaining work:** speed thresholds and the window length are unvalidated; on this clip tracks seen for at least 1 s had a median speed of 0.20 body heights per second, below the 0.6 to 0.9 the spec expects for walking (cause unknown). Revisit with RUNNING in Week 4.
- **Linked experiments:** EX-04

### IM-06: Storage, pipeline, annotator, cancel flag and main.py implementation choices
- **Status:** Decided (implementation choices). One small addition to the spec Section 11 contract: the `cancel_requested` column on `jobs`.
- **Date resolved:** 2026-12-05
- **Choices:**
  - Storage: `jobs` has the full spec column list. Progress is a fraction from 0.0 to 1.0. Job status is a plain string checked against `JOB_STATUSES` (no enum, so `schemas.py` is unchanged). Paths come from settings.
  - Pipeline: a track point's x, y is the smoothed foot point; box width and height come from the raw detection box. Detections without a track ID are skipped. Progress is `(frame.idx + 1) / frame_count`, flushed with the track points every `progress_every_n_frames`. A loop failure sets FAILED and re-raises. The detector can be injected for tests.
  - Annotator: `video/annotator.py` is outside the spec Section 6 structure. A failed annotated video never fails the job: it ends DONE with `jobs.error` starting `WARNING: annotated video failed:` (this stretches the meaning of `error`). The raw file is kept if the re-encode or the loop fails. Four settings added: `write_annotated_video`, `h264_crf`, `h264_preset`, `reencode_timeout_s`.
  - Cancel flag (spec 12.3): new column `jobs.cancel_requested` (0 or 1), with an `ALTER TABLE` migration for databases made before Step 23. `Storage.request_cancel` is for the dashboard, `Storage.is_cancel_requested` for the pipeline. The pipeline reads the flag at each flush point, so a cancel takes effect within `progress_every_n_frames` processed frames. On cancel: flush track points, delete the raw video, set CANCELLED with no error, return normally with `cancelled` True. A cancel in the last frames after the final flush point ends DONE.
  - `main.py analyze --job ID`: the video is at `data/videos/<job_id>/<video_name>` (spec Section 11 layout). Exit codes: 0 DONE or CANCELLED, 1 FAILED, 2 bad input. A missing video file sets the job FAILED. The `dashboard` command exits 2 with "not implemented yet".
- **Rationale:** smallest change that keeps the dashboard free of analysis code (spec 12.3) and the pipeline free of UI code; the status column is not reused for cancelling because the pipeline would then have to avoid overwriting it.
- **Checks done:** storage 28 checks, pipeline 10 checks (including cancel and `main.py` input errors), all on synthetic data. `main.py analyze --job 1` on walk_01.mp4 ended DONE with 103 frames and 1392 track points, the same as the direct runner.
- **Remaining work:** cancel from a separate process is untested. The dashboard must copy uploads to the video path convention when it creates a job. IM-01 item still open: `id` fields of `Observation` and `Event` when their tables are written.
- **Linked experiments:** EX-05, EX-03
