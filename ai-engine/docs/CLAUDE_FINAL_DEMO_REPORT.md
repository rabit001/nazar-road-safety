# NAZAR Hackathon Demo Video — Final Production Report

**Output Video:** `<repo>\ai-engine\demo\NAZAR_CLAUDE_FINAL_DEMO.mp4`
**Production Script:** `<repo>\ai-engine\demo\build_claude_final_demo.py`
**Event:** Road Safety Hackathon 2027
**Presenter:** Rabit Mansuri (Solo Developer, CSE — AI & Machine Learning)

---

## 1. Original Source Used
- **Primary Recording:** `C:\Users\rabit.mansuri\Downloads\20261219_165100.mp4`
  - **Duration:** `00:02:20.12` (140.12 seconds)
  - **Video:** HEVC (`hvc1`), `1920x1080`, `30.01 fps`
  - **Audio:** AAC (`mp4a`), `48000 Hz`, stereo, `256 kb/s`
- **Problem Footage:** Real Indian traffic clip from `<repo>\ai-engine\data\uploads\job_d63b3045fab3.mov`
- **Application Footage:** Genuine live browser capture of the NAZAR web application (`http://127.0.0.1:5173`) recorded via Playwright at `1920x1080`.

---

## 2. Editing Timeline
Per user request, the original recording is preserved at **1.0x normal speed** (`140.12s`, CFR-synced to prevent any VFR A/V drift) without any speed-up, framed by clean 2.5s intro and outro branding cards (`145.17s` total). Visuals are strictly aligned to the speech and switch back to full-screen facecam during the conclusion so no static screen lingers:

| Time Range | Duration | Segment | Visuals & Composition |
| :--- | :--- | :--- | :--- |
| `00:00.0 – 00:02.5` | 2.5s | **Opening Title Card** | Minimal white/navy/blue NAZAR branding card with fade-in/out |
| `00:02.5 – 00:17.3` | 14.8s | **Introduction** | Full-screen facecam with clean lower-third badge (`Rabit Mansuri • CSE (AI & ML) • Solo Developer`) |
| `00:17.3 – 00:37.0` | 19.7s | **Problem Explanation** | Raw Indian traffic footage (`job_d63b3045fab3.mov`) + `01 PROBLEM` badge + blue-framed facecam PiP (`428x244`) |
| `00:37.0 – 01:16.5` | 39.5s | **NAZAR AI Output** | Real YOLOv8s COCO + ByteTrack annotated detection & tracking output on `job_d63b3045fab3.mov` + `02 NAZAR AI` badge + framed facecam PiP |
| `01:16.5 – 01:53.5` | 37.0s | **Platform Tour** | Dynamic live NAZAR UI tour (Dashboard, Video Monitoring + Detector selection, Risk Events, Analytics) + `03 PLATFORM` badge + framed facecam PiP |
| `01:53.5 – 02:22.6` | 29.1s | **Conclusion & Roadmap** | Full-screen facecam (prototype status, solo development summary, closing remarks) |
| `02:22.6 – 02:25.1` | 2.5s | **Closing Branding** | Clean NAZAR closing card (`Making Indian Roads Safer • Road Safety Hackathon 2027`) |

---

## 3. Actual Application Sections Captured
Recorded live from the running NAZAR frontend (`http://127.0.0.1:5173`) connected to the healthy FastAPI backend (`http://127.0.0.1:8000/api/health`, MongoDB `connected`):
- **Dashboard** — System overview and health status
- **Video Monitoring** — Detector selection and video processing workflow
- **Risk Events** — Logged near-miss/risk events table
- **Analytics** — Interactive charts and summary metrics

---

## 4. Audio & Subtitle Details
- **Voice Preservation:** Original spoken audio from `20261219_165100.mp4` preserved (no AI voice synthesis or rewriting).
- **Audio Enhancement:** `highpass=f=80`, dynamic range compression (`acompressor`), and EBU R128 loudness normalization (`loudnorm=I=-16:TP=-1.5:LRA=11`).
- **Subtitles:** Burned-in English `.ass` subtitles (Arial 38pt, white text with dark navy `#0F172A` outline/backing) time-aligned to the paced audio.

---

## 5. Final Duration & Technical Specifications
- **Duration:** `145.12 seconds` (`00:02:25.12` at 1.0x normal speed)
- **Resolution:** `1920x1080` (16:9)
- **Frame Rate:** `30 FPS`
- **Video Codec:** H.264 (`libx264`, `yuv420p`, CRF 18)
- **Audio Codec:** AAC stereo, `48000 Hz`, `192 kb/s`

---

## 6. Limitations
- No background music track was added to keep the presenter's voice maximally clear and avoid licensing/mixing issues.
- The UI capture was automated via Playwright navigating the live dashboard; no artificial or fabricated detection results were added.
