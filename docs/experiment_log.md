# Sentinel AI: Experiment Log

Measured results only. Architectural decisions go in decision_log.md.
Every entry records: question, spec reference, environment (Codespaces or
Colab, machine, runtime type), library and model versions, settings, clip
and conditions, observed result, resulting decision, linked decision-log ID.
Untested items stay "Not run". Last updated: 2026-12-03

## Index

| ID | Question | Spec ref | Linked decision | Status |
| --- | --- | --- | --- | --- |
| EX-01 | YOLO26 pose weights load in the pinned Ultralytics version; knife class exists in the detection model's names | 2.2, 10.1 | OI-04 | Not run |
| EX-02 | track() with bytetrack.yaml and persist=True works frame by frame with the pose model | 2.2 | none | Not run |
| EX-03 | CPU inference speed in Codespaces (model size, stride, resolution) | 2.3 | OI-07 | Not run |
| EX-04 | Tracker ID behaviour at the chosen stride | 2.3 | none | Not run |
| EX-05 | Browser playback of the H.264 annotated video; ffmpeg availability | 2.3 | none | Not run |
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

### EX-08: Gemini quota and data-use terms for my tier (Partly run)

- **ID / title:** EX-08, Gemini quota and data-use terms for my tier
- **Date and environment:** 3 December 2026. Browser reading only (Google AI Studio, the Gemini API terms page and the Gemini model page); no machine or runtime used.
- **Versions:** not applicable
- **Settings:** not applicable
- **Clip and conditions:** not applicable
- **Acceptance criteria (written before running):** Written after the reading, not before: the check counts as done if the tier, the data-use wording (with page and date) and the rate limits (with model names) are recorded, so a decision on sending footage crops to Gemini can be made.
- **Observed result:**
  - Tier: free tier, project "Default Gemini Project".
  - Data-use terms, read at https://aistudio.google.com/docs/terms#use-generated on 3 December 2026, section "How Google Uses Your Data" for Unpaid Services (includes AI Studio and the unpaid Gemini API quota): submitted content and generated responses are used to provide, improve and develop Google products and machine-learning technologies; human reviewers may read, annotate and process API input and output, after it is disconnected from the Google Account, API key and Cloud project; the page says not to submit sensitive, confidential or personal information to Unpaid Services. The page also says the Paid Services terms apply on free quota for users in the EEA, Switzerland and the UK.
  - Rate limits as shown in AI Studio on 3 December 2026 (free tier), Text-out models with non-zero limits, RPM / TPM / RPD: Gemini 3.5 Flash Lite 15 / 250K / 500; Gemini 3.1 Flash Lite 15 / 250K / 500; Gemini 2.5 Flash Lite 10 / 250K / 20; Gemini 4 Hydrogen 5 / 250K / 20; Gemini 3.8 Flash 5 / 250K / 20; Gemini 3.6 Flash 5 / 250K / 20; Gemini 3 Flash 5 / 250K / 20.
  - Text-out rows showing 0 / 0 / 0: Gemini 4 Neon, 4 Carbon, 4 Argon, 3.1 Pro, 2 Flash, 2 Flash Lite.
  - "Gemini 4 Live" is a Live API row (RPM unlimited, TPM 65K, RPD unlimited). It is not used for this project.
  - Model page (https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite, read 3 December 2026): model code gemini-3.5-flash-lite accepts text, image, video, audio and PDF input, outputs text, and lists structured outputs as supported.
  - All usage counters read 0.
- **Limitations of this test:** limits and terms can change. Image input and structured output were read from the model page, not tested on real crops. The terms were read once by the developer and not legally reviewed. The Paid Services section was not read. The reading of the 0 / 0 rows as "no free quota" is an inference.
- **Resulting decision:** none yet. Provisional model preference: gemini-3.5-flash-lite (listed with image input and structured outputs; not yet tested). To be confirmed in Week 7 (D17). Footage will be filmed by the developer with friends who agree to the human-review wording (to be recorded in the footage protocol, Task 4). No API key has been stored. The per-minute limit (10) and per-job cap (20) stay at their initial values until Week 7. Linked decision-log ID: none.