# NAZAR M19 – Cinematic Voice-Synchronized Hackathon Video Production Report

**Date:** 2026-12-19
**Final Output:** `ai-engine/demo/NAZAR_CINEMATIC_FINAL_DEMO.mp4`
**Master Recording:** `C:\Users\rabit.mansuri\Downloads\20261219_165100.mp4`

---

## 1. Output Specifications & Verification

| Metric | Master Recording | Final Export (`NAZAR_CINEMATIC_FINAL_DEMO.mp4`) |
| :--- | :--- | :--- |
| **Duration** | `140.12s` (`02:20.12`) | `140.13s` (`02:20.13`) |
| **Resolution** | `1920x1080` (16:9) | `1920x1080` (16:9) |
| **Frame Rate** | `30 fps` | `30 fps` |
| **Video Codec** | `hevc` | `h264` (`yuv420p`, CRF 18) |
| **Audio Codec** | `aac` (48 kHz stereo) | `aac` (48 kHz stereo, 192 kbps) |
| **File Size** | `597.5 MB` | `132.9 MB` (`132,856,634` bytes) |

> **Duration & Voice Integrity Note:** The complete original spoken presentation (`140.12s`) is preserved 1:1 without cutting sentences, increasing playback speed, altering pitch, or replacing the voice. If a hackathon submission portal enforces a strict `120s` (2:00) cap, this conflict is reported explicitly rather than sacrificing the original speech.

---

## 2. Scene Timeline & Voice Synchronization

Audio speech boundaries were verified using `librosa` (`1.1.0`) on the extracted master audio (`127` speech segments across `140.12s`):

| Scene | Time Range | Duration | Visuals & Direction |
| :--- | :--- | :--- | :--- |
| **Scene 1 – Personal Introduction** | `00:00.00 – 00:14.80` | `14.80s` | Full-screen facecam with subtle color polish + NAZAR title card (*NAZAR · Near-miss Analytics and Zone-based Alert Response*) |
| **Scene 2 – Road Safety Problem** | `00:14.80 – 00:34.50` | `19.70s` | Real Indian traffic footage (`video95.MOV`) + section badge + natural 16:9 top-right PiP facecam (`352x198`) |
| **Scene 3 – NAZAR AI Detection** | `00:34.50 – 01:12.50` | `38.00s` | Real NAZAR AI processed output of `video95.MOV` (`video95_annotated.mp4`) showing genuine bounding boxes, class labels, tracking IDs & motion trails + PiP facecam |
| **Scene 4 – Live NAZAR Web Dashboard** | `01:12.50 – 02:02.30` | `49.80s` | Live Playwright capture (`1920x1080`) of the running White & Simple NAZAR dashboard (`Dashboard` -> `Video Monitoring` + `NAZAR Combined Detector` + live `video95.MOV` upload/processing -> `Risk Events` -> `Analytics`) + PiP facecam |
| **Scene 5 – Closing** | `02:02.30 – 02:20.12` | `17.82s` | Clean navy NAZAR closing screen (*NAZAR · Near-miss Analytics and Zone-based Alert Response · Road Safety Hackathon 2027*) with smooth fade-in and fade-out |

---

## 3. Audio, Subtitles & Tooling Used

- **librosa (`1.1.0`)**: Analyzed master audio duration (`140.12s`) and speech/silence intervals (`librosa.effects.split`) to align scene transitions to natural pauses.
- **Playwright (`1.66.1`)**: Recorded the live running NAZAR frontend (`http://localhost:5173`) and backend (`http://localhost:8000`) with a real `video95.MOV` upload job.
- **FFmpeg (`9.1`)**: Composited all 5 scenes at `1920x1080` `30fps`, burned in `ai-engine/demo/subtitles.ass`, and mixed a subtle low-volume ambient pad (`volume=0.08`, lowpass `380 Hz`) under the untouched original voice (`volume=1.0`).
- **Lemo-Opuscar & Video ShotCraft**: Inspected installed `SKILL.md` files; full code-film/Remotion workflows were not executed because their full repositories were not cloned into the project.

---

## 4. Visual Verification Evidence

Extracted and visually inspected frames from all 5 scenes of `NAZAR_CINEMATIC_FINAL_DEMO.mp4`:
- `5s` (Scene 1): Full-screen facecam, title card, and subtitle verified.
- `22s` (Scene 2): Indian traffic footage, PiP facecam, and subtitle verified.
- `45s` (Scene 3): Real AI bounding boxes, tracking IDs, PiP facecam, and subtitle verified.
- `92s` (Scene 4): Live White & Simple NAZAR Web Dashboard (`Video Monitoring` with live `video95.MOV` processing), PiP facecam, and subtitle verified.
- `130s` (Scene 5): Clean NAZAR closing screen and subtitle verified.
