# Sentinel AI

Decision-support prototype that analyses prerecorded surveillance-style video.
It detects and temporarily tracks people, derives posture, movement and scene
observations, correlates them into explainable events (BEIE), and selectively
asks a secondary model to verify candidate objects. A human operator reviews
the results in a dashboard.

Status: planned. Nothing is implemented yet.

## Setup

To be written in Week 12 (clean-clone setup). Primary environment: GitHub Codespaces.

## Licence

This project uses Ultralytics YOLO, which is licensed under AGPL-3.0. The full
source of this project is published under AGPL-3.0 to comply.

## Limitations

- Prerecorded video only; fixed camera; oblique or front elevated viewpoint.
- Tracking IDs are temporary labels inside one video, never identities.
- Thresholds are demonstration-scale values, not deployment values.
- Output is evidence for human review, not proof of intent or criminality.
- The system does not identify people or contact any authority.
- No claim of real-time speed or zero false alerts.
