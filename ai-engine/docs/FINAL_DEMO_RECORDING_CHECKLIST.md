# NAZAR — Final 2-Minute Demo Recording Checklist

## 1. Security & Privacy Pre-Check
- [ ] Confirm `ai-engine/.env` is **never** opened or visible on screen (contains `NAZAR_MONGODB_URI`).
- [ ] Confirm no terminal windows display credentials, tokens, or raw dataset paths with private data.
- [ ] Use only `D:\NAZAR-DATA\videos\video95.MOV` (or pre-rendered annotated outputs from `D:\NAZAR-DATA\eval_video_samples\`).

## 2. Backend & MongoDB Startup Checks
- [ ] Start FastAPI from `ai-engine`:
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
  ```
- [ ] Verify health and MongoDB Atlas connectivity:
  ```powershell
  curl http://127.0.0.1:8000/api/health
  ```
  Expected: `{"status":"healthy","service":"nazar-ai-engine","database":"connected"}`.
- [ ] Confirm `NAZAR_VEHICLE_MODEL_PATH` and `NAZAR_PEDESTRIAN_MODEL_PATH` are set in `ai-engine/.env`.

## 3. Frontend Startup Checks
- [ ] Start Vite from `frontend`:
  ```powershell
  npm run dev -- --host 127.0.0.1 --port 5173
  ```
- [ ] Open `http://127.0.0.1:5173` in Chrome/Edge at `1920x1080` (100% zoom) with DevTools closed.
- [ ] Verify Dashboard (`/`), Video Monitoring (`/monitoring`), Risk Events (`/events`), and Analytics (`/analytics`) load without console errors.

## 4. Screen Recording & Audio Setup
- [ ] Set screen recorder to `1920x1080`, 30 FPS, capturing only the browser window.
- [ ] Test microphone levels (clear voice, no background hum or clipping).
- [ ] Close notifications, chat popups, and unrelated browser tabs.

## 5. Exact Screens & Actions to Demonstrate
1. **0:00–0:20 (`/`):** Show Dashboard health & event summary.
2. **0:20–0:50 (`/monitoring`):** Open the detector selector (`coco`, `vehicle`, `combined`) and explain the 8 canonical classes and IDD pedestrian pilot recall (`0.3977`).
3. **0:50–1:20 (`/events`):** Open a `high` or `medium` event modal showing `track_id_a`, `track_id_b`, `ttc_seconds`, and the prototype disclaimer.
4. **1:20–1:45 (`/monitoring` → `/analytics`):** Show persisted job history (`300` of `420` frames processed) and live MongoDB-backed Analytics charts.
5. **1:45–2:00 (`/`):** Return to Dashboard for closing remarks.

## 6. Backup Assets (If Live Processing Fails)
- [ ] Pre-load `D:\NAZAR-DATA\eval_video_samples\m165_validation\m165_validation_report.json` summary (`job_e88c986abc0e`, `300` frames, `548` events).
- [ ] Have `D:\NAZAR-DATA\eval_video_samples\m108_combined_validation\` annotated frames ready if needed.

## 7. Final Video & Audio Verification
- [ ] Confirm total video duration is **<= 2:00** (120 seconds).
- [ ] Verify audio is clear and synchronized with screen transitions.
- [ ] Verify no credentials, `.env` contents, or unverified claims appear in the recording.
