# NAZAR M20.1 — Safe Pre-Commit Inspection & Classification Report

**Repository:** `C:\Users\rabit.mansuri\NAZAR`
**Branch:** `main`
**HEAD:** `c5c0326274f551936996f9f32788b803d6cec33b` (`origin/main` matches)
**Total Untracked Files:** `104` files (`2483.97 MB`)
**Modified Tracked Files:** `12` files (`frontend/src/...`, `181 insertions, 135 deletions`)

---

## 1. Dashboard Changes (`frontend/src/`)
All 12 modified files belong to the **M17.5 White & Simple** dashboard redesign:
- `frontend/src/index.css`
- `frontend/src/components/Badges.jsx`, `Header.jsx`, `Layout.jsx`, `Sidebar.jsx`, `StateMessage.jsx`
- `frontend/src/pages/Analytics.jsx`, `CameraLocations.jsx`, `Dashboard.jsx`, `RiskEvents.jsx`, `Settings.jsx`, `VideoMonitoring.jsx`
- **Build Check (`npm run build`):** Passed (`✓ built in 2.43s`).

---

## 2. Repository Hygiene Findings
- **Tracked `.venv`:** `ai-engine/.venv/` is currently tracked in Git (`git ls-files` shows `Lib/site-packages/...` and `Scripts/...`).
- **Tracked `.env`, `.pt`, `.onnx`, `.engine`, `.mp4`, `.mov`:** None found in `git ls-files`.

---

## 3. Untracked Entries Classification

### Category 1 — Important Source Code to Preserve
- `ai-engine/audit_uvh26.py`, `audit_uvh26_full_integrity.py`, `benchmark_hf_concurrency.py`, `create_uvh26_pilot_manifest.py`, `evaluate_uvh26_baseline.py`, `evaluate_uvh26_test.py`, `evaluate_uvh26_trained.py`, `fix_uvh26_full_labels.py`, `inspect_uvh26*.py`, `prepare_uvh26_*.py`, `reconcile_uvh26_full_counts.py`, `test_uvh26_download.py`, `train_uvh26_5k.py`, `train_uvh26_pilot.py`, `verify_uvh26_full.py`, `verify_uvh26_pilot.py` (~72 KB total) — local UVH-26 dataset/training/eval scripts. Keep local or commit separately if desired.

### Category 2 — Documentation to Preserve & Potentially Commit
- `ai-engine/docs/FINAL_DEMO_SCRIPT.md` (`3.3 KB`)
- `ai-engine/docs/FINAL_DEMO_RECORDING_CHECKLIST.md` (`2.8 KB`)
- `ai-engine/docs/M17_4_FINAL_DEMO_VERIFICATION.md` (`2.4 KB`)
- `ai-engine/docs/M17_5_DASHBOARD_REDESIGN_REPORT.md` (`3.6 KB`)
- `ai-engine/docs/CLAUDE_FINAL_DEMO_REPORT.md` (`4.0 KB`)
- `ai-engine/docs/M18_4_VIDEO_TOOLS_SETUP_REPORT.md` (`3.8 KB`)
- `ai-engine/docs/M19_CINEMATIC_VIDEO_PRODUCTION_REPORT.md` (`4.0 KB`)

### Category 3 — Demo Source/Project Scripts to Preserve
- `ai-engine/demo/subtitles.ass` (`2.8 KB`), `render_facecam.py` (`2.4 KB`), `build_claude_final_demo.py` (`13.2 KB`), `openfilm_project/film.html` (`0.2 KB`)
- `ai-engine/video-tools/work/build_m19_demo.py` (`4.5 KB`), `capture_dashboard.py` (`3.2 KB`), `make_overlays.py` (`3.3 KB`)
- `ai-engine/annotations/traffic_before_bbox_fix.json` (`7.2 KB`)

### Category 4 — Generated Outputs (Keep Local / Exclude from Git)
- `ai-engine/demo/NAZAR_FINAL_HACKATHON_DEMO.mp4` (`17.2 MB`), `NAZAR_FINAL_HACKATHON_DEMO_v2.mp4` (`60.7 MB`), `NAZAR_FINAL_RAW_EDIT_DEMO.mp4` (`54.6 MB`), `NAZAR_CLAUDE_FINAL_DEMO.mp4` (`119.2 MB`), `NAZAR_CINEMATIC_FINAL_DEMO.mp4` (`171.5 MB`)
- `ai-engine/demo/captures/*.png`, `ai-engine/demo/live_ui_video/*.webm`, `ai-engine/demo/voice_original.wav` (`4.3 MB`)
- `ai-engine/video-tools/work/*.jpg`, `overlays/*.png`, `ui_video/*.webm`, `final_audio_check.wav`, `master_audio.wav`, `video_only.mp4` (`168.2 MB`)

### Category 5 — Dependencies & Caches (Must Not Enter Git)
- `ai-engine/.venv/` (currently tracked — should be untracked via `git rm -r --cached ai-engine/.venv` in a dedicated hygiene step).

### Category 6 — Large Raw/Intermediate Media Requiring Manual Review
- `ai-engine/demo/20261219_165100.mp4` (`569.8 MB`)
- `ai-engine/demo/facecam_30fps.mp4` (`136.6 MB`) & `openfilm_project/media/facecam.mp4` (`136.6 MB`)
- `ai-engine/demo/openfilm_project/media/video95.MOV` (`26.7 MB`) & `video95_annotated.mp4` (`43.6 MB`)
- `ai-engine/video-tools/work/facecam_cfr30.mp4` (`316.2 MB`), `facecam_cfr_exact.mp4` (`319.7 MB`), `facecam_locked.mp4` (`319.5 MB`)
