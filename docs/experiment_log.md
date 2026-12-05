# Sentinel AI: Experiment Log

Measured results only. Architectural decisions go in decision_log.md.
Every entry records: question, spec reference, environment (Codespaces or
Colab, machine, runtime type), library and model versions, settings, clip
and conditions, observed result, resulting decision, linked decision-log ID.
Untested items stay "Not run". Last updated: 2026-12-05

## Index

| ID | Question | Spec ref | Linked decision | Status |
| --- | --- | --- | --- | --- |
| EX-01 | YOLO26 pose weights load in the pinned Ultralytics version; knife class exists in the detection model's names | 2.2, 10.1 | OI-04 | Done |
| EX-02 | track() with bytetrack.yaml and persist=True works frame by frame with the pose model | 2.2 | none | Done |
| EX-03 | CPU inference speed in Codespaces (model size, stride, resolution) | 2.3 | OI-07 | Done (rough) |
| EX-04 | Tracker ID behaviour at the chosen stride | 2.3 | none | Not run |
| EX-05 | Browser playback of the H.264 annotated video; ffmpeg availability | 2.3 | none | Done (partial) |
| EX-06 | Fall window (1.5 s) vs posture stability (1.0 s) interaction | 2.3, 8 | OI-02 | Not run |
| EX-07 | Gate G1 knife feasibility on own footage | 14.1 | OI-04 | Not run |
| EX-08 | Gemini quota and data-use terms for my tier | 2.2 | none | Partly run |
| EX-09 | Rule-based posture accuracy per class, including sitting vs standing, per clip type | 8.1 | OI-08 | Not run |

## Entry template

- **ID / title:**
- **Date and environment:** (Codespaces or Colab; machine, cores, RAM; runtime type)
- **Versions:** Python, Ultralytics, model name and size, other libraries
- **Settings:** stride, resolution, thresholds
- **Clip and conditions:** filename, duration, camera angle, people count
- **Acceptance criteria (written before running):**
- **Observed result:**
- **Limitations of this test:**
- **Resulting decision:** (and the linked decision-log ID)

## Entries

### EX-01 (pose part): YOLO26 pose weights load
- **Date and environment:** 2026-12-03, Codespaces, CPU only (cores and RAM not recorded)
- **Versions:** Python 3.14.2, ultralytics 8.4.226, torch 2.15.0+cpu, torchvision 0.29.2+cpu, opencv-python-headless 5.1.0.95, numpy 2.5.4, model yolo26n-pose.pt
- **Settings:** defaults, one image, no tracking
- **Clip and conditions:** Ultralytics sample image bus.jpg (640x480)
- **Acceptance criteria:** weights download and load; pose output has 17 keypoints per person.
- **Observed result:** loaded; 4 persons; keypoints shape (4, 17, 3); 324.8 ms inference on the single first call (includes warm-up).
- **Limitations of this test:** one image; not a speed benchmark; the detection model and knife class are not tested; tracking is not tested.
- **Resulting decision:** none. Pose weights usable. The knife-class check (EX-01, second half) and EX-02 remain.

### EX-01 (detection part): knife class in COCO detection model
- **Date and environment:** 2026-12-03, Codespaces, CPU only
- **Versions:** Python 3.14.2, ultralytics 8.4.226, model yolo26n.pt
- **Acceptance criteria:** model loads; names list has 80 classes including person and knife.
- **Observed result:** 80 classes; knife = 43; person = 0.
- **Limitations of this test:** checks the class list only. Whether the detector finds a real knife in footage is not tested (EX-07, Gate G1).
- **Resulting decision:** none. OI-04 stays as decided (knife only); the class exists.

### EX-02: track() with ByteTrack and persist=True, frame by frame
- **Date and environment:** 2026-12-04, Codespaces, CPU only (cores and RAM not recorded)
- **Versions:** Python 3.14.2, ultralytics 8.4.226, model yolo26n-pose.pt, lap 0.5.14 (installed automatically by Ultralytics AutoUpdate on first use; now pinned in requirements.txt)
- **Settings:** tracker bytetrack.yaml, persist=True, one frame per call, first 60 frames, no stride, no resize
- **Clip and conditions:** data/walk_01.mp4, 768x432, 30 fps, 309 frames, H.264. Elevated view. Getty Images preview with a faint watermark; test-only, not for demo, evaluation or Gemini. Page title and ID not recorded.
- **Acceptance criteria:** 60 frames processed with track IDs returned and no error.
- **Observed result:** frames 60; 19 distinct track IDs (1 to 12, 16, 18, 19, 24, 27, 28, 29); 11 to 14 people per frame; 18.1 s total including the lap install and model warm-up.
- **Limitations of this test:** the ID count says nothing about tracking quality (EX-04). The time is not an EX-03 result. No stride and no ground truth. 60 frames is about 2 s of video.
- **Resulting decision:** none. The tracking call pattern works with the pose model. Spec 2.2 claim confirmed for this clip and version.
- **Visual check (2026-12-04):** frame 30 inspected by eye; all boxes and skeletons sat on real people. One frame only, so it says nothing about missed people elsewhere in the clip.

### EX-03: rough CPU speed of track() (pose model, ByteTrack)
- **Date and environment:** 2026-12-04, Codespaces, CPU only, 2 cores, 7.8 GiB RAM (5.9 GiB available), no swap. torch threads: 1.
- **Versions:** Python 3.14.2, ultralytics 8.4.226, torch 2.15.0+cpu, model yolo26n-pose.pt, lap 0.5.14
- **Settings:** tracker bytetrack.yaml, persist=True, one frame per call, no stride, imgsz 640 and 480, fresh model per run, 5 warm-up frames skipped, 60 frames timed
- **Clip and conditions:** data/walk_01.mp4, 768x432, 30 fps, 11 to 14 people per frame (Getty preview, test-only)
- **Acceptance criteria:** both sizes complete 60 timed frames with no error. (No speed target; this is a rough measurement.)
- **Observed result:** imgsz 640: median 84 ms, mean 88 ms, p95 106 ms, max 145 ms, about 11.9 FPS. imgsz 480: median 54 ms, mean 57 ms, p95 72 ms, max 79 ms, about 18.4 FPS.
- **Limitations of this test:** times the model and tracker call only (no decoding, analysers, SQLite or encoding). One clip, one model size (n), one machine. Detection quality at 480 not checked. Thread count not varied. Other tabs and processes were not controlled beyond a request to close them.
- **Resulting decision:** none. Stride and imgsz stay open until the vertical slice measures the full pipeline and quality at the smaller size is checked (spec 18).

### EX-05: ffmpeg availability and browser playback of H.264 output
- **Date and environment:** 2026-12-04, Codespaces, CPU only, 2 cores, 7.8 GiB RAM.
- **Versions:** Python 3.14.2, imageio-ffmpeg 0.8.2 (bundled ffmpeg 9.0.2, encoder libx264), opencv-python-headless 5.1.0.95
- **Settings:** libx264, pix_fmt yuv420p, movflags +faststart, first 5 s of the clip, no resize
- **Clip and conditions:** data/walk_01.mp4 (768x432, 30 fps), output data/ex05_test.mp4 (Getty preview, test-only)
- **Acceptance criteria:** an ffmpeg binary with an H.264 encoder is available; a re-encoded file opens in OpenCV as H.264; the file plays in a browser.
- **Observed result:** system ffmpeg is not installed. The bundled binary from imageio-ffmpeg installs on Python 3.14 and lists libx264. Re-encode: 150 frames, 30 fps, 768x432, codec tag h264, 979,738 bytes. The developer reported that the file plays in the browser.
- **Limitations of this test:** playback was checked by hand once, through the Codespaces file preview only, not downloaded to a local machine. Streamlit st.video playback is untested until Week 9. One browser. The input was the original clip, not an OpenCV mp4v file, so the mp4v-to-H.264 step is untested. Encode time not measured.
- **Resulting decision:** none. Bundled ffmpeg via imageio-ffmpeg is the working route for spec 12.4. System ffmpeg is not needed.

### EX-03 follow-up: pipeline loop timing on walk_01.mp4
- **Date and environment:** 2026-12-05, Codespaces, 2 cores, 7.8 GiB RAM, torch threads 1, CPU only
- **Versions:** Python 3.14.2, ultralytics 8.4.226, torch 2.15.0+cpu, yolo26n-pose.pt
- **Settings:** target_fps 10 (stride 3), processing_max_side 640, pose_imgsz 640, pose_conf 0.25, bytetrack.yaml
- **Clip and conditions:** data/walk_01.mp4 (768x432, 30 fps), 103 processed frames, about 13.5 tracked people per frame
- **Acceptance criteria:** none written; descriptive timing, not a pass/fail test.
- **Observed result:** stage timings: detect median 87 ms (first call 1382 ms, warm-up), decode+resize 0.71 s total, TrackStore 0.008 s total. PipelineRunner.run() with a preloaded detector: 10.8 s for 103 frames (about 9.5 processed FPS), status DONE, 1392 track points. Import of HumanDetector 1.5 s. Box height at processing size: p5 82 px, p25 124 px, median 159 px, min 52 px. 42 distinct track IDs in about 10 s with 11 to 14 people in view (not analysed; see EX-04).
- **Limitations of this test:** one clip, one run per measurement, 2 cores. An earlier run that included the lazy import took 36.8 s; about 24 s of that is unexplained (cold start suspected, not verified, not reproduced). Keypoint quality for the smaller people was not checked.
- **Resulting decision:** none. Do not quote 2.8 FPS as a speed figure.

### EX-05 follow-up: mp4v to H.264 annotated video in the pipeline
- **Date and environment:** 2026-12-05, Codespaces, 2 cores, 7.8 GiB RAM, CPU only
- **Versions:** Python 3.14.2, ultralytics 8.4.226, imageio-ffmpeg 0.8.2, opencv-python-headless 5.1.0.95, yolo26n-pose.pt
- **Settings:** stride 3 (10 fps output), libx264, crf 23, preset veryfast, yuv420p, +faststart
- **Clip and conditions:** data/walk_01.mp4 (768x432, 30 fps), real HumanDetector, temporary database (Getty preview, test-only)
- **Acceptance criteria:** none written beforehand; descriptive check.
- **Observed result:** status DONE, error None. annotated.mp4 768x432, 10 fps, 103 frames read back with OpenCV, H.264 High, yuv420p, 2101 KB. Raw file deleted after the re-encode. The developer checked by eye in the Codespaces file preview: boxes follow people and IDs are clearly visible. A second run through `main.py analyze --job 1` gave the same counts (103 frames, 1392 track points) and a 2,151,838-byte file.
- **Limitations of this test:** one clip. Preview in Codespaces only; Streamlit st.video playback still untested (Week 9). Odd frame sizes (the even-size scale filter) untested.
- **Resulting decision:** none. The mp4v-to-H.264 step works on this clip. Linked decision: IM-06.

### EX-03 second follow-up: full run() time including video output
- **Date and environment:** 2026-12-05, Codespaces, 2 cores, 7.8 GiB RAM, CPU only
- **Clip and conditions:** same as the EX-05 follow-up above
- **Observed result:** run() took 35.3 s in total, including the lazy HumanDetector import, model load, writing the annotated video and re-encoding it.
- **Limitations of this test:** NOT a speed figure. This run is consistent with the earlier slow run (36.8 s) but does not explain it, and it also includes writing and re-encoding. The slowness is unexplained and not reproduced under controlled conditions. The `main.py` run on the same clip was not timed.
- **Resulting decision:** none. Do not quote 35.3 s or 2.8 FPS.

### EX-04 preparation notes (2026-12-05, source reading only, NOT a result)
- Status stays Not run. Nothing was measured.
- bytetrack.yaml defaults (ultralytics 8.4.226): track_buffer 30, track_high_thresh 0.25, track_low_thresh 0.1, new_track_thresh 0.25, match_thresh 0.8.
- byte_tracker.py line 270: max_frames_lost = args.track_buffer. No frame_rate match in track.py or byte_tracker.py. So the buffer appears to count processed frames, not video time: about 3 s at stride 3 on a 30 fps clip, about 1 s at stride 1. Inferred from grep only; usage of max_frames_lost not read.
- Our pose_conf is 0.25 while track_low_thresh is 0.1. If the model drops detections below 0.25 before the tracker, ByteTrack's low-score second stage gets nothing to match. Untested inference.
- Plan: stride 1 and 3 on walk_01.mp4, default buffer; optional third run with conf 0.1; manual ID-switch count on one 10 s segment with causes. Any buffer change would use a copied yaml in the repo and be logged as a decision.
