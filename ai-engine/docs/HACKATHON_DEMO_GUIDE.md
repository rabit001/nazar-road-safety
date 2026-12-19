# NAZAR Hackathon Demo Guide

> **Prototype Disclaimer:** NAZAR is an AI-powered road-safety monitoring **prototype**. Risk analytics operate in image-space pixels without camera calibration and do **not** represent validated real-world accident prediction or proven accident reduction.

---

## 1. Prerequisites

- **Backend environment:** `C:\Users\rabit.mansuri\NAZAR\ai-engine\.venv` (Python 3.12, FastAPI, Ultralytics, OpenCV, PyMongo)
- **Frontend environment:** `C:\Users\rabit.mansuri\NAZAR\frontend` (Node.js 22+, npm 10+, Vite 6)
- **MongoDB Atlas:** Configured in `ai-engine/.env` (`NAZAR_MONGODB_URI`, `NAZAR_MONGODB_DB`, `NAZAR_MONGODB_COLLECTION`)
- **Model Checkpoints (Local `D:\NAZAR-DATA`):**
  - Vehicle (7-class): `D:\NAZAR-DATA\runs\uvh26_5k\yolov8s_960_e50\weights\best.pt`
  - Pedestrian (1-class): `D:\NAZAR-DATA\runs\idd_pedestrian_pilot\yolov8s_640_e30\weights\best.pt`
- **Demo Video:** `D:\NAZAR-DATA\videos\video95.MOV` (`1920x1080`, 30 FPS, 420 frames, 14s; vehicle-only clip, reuse license unverified — do not redistribute)

---

## 2. Launch Commands

### Terminal 1 — FastAPI Backend
```powershell
cd C:\Users\rabit.mansuri\NAZAR\ai-engine
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Terminal 2 — React/Vite Frontend
```powershell
cd C:\Users\rabit.mansuri\NAZAR\frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open **`http://127.0.0.1:5173`** in the browser.

---

## 3. 5–7 Minute Demo Sequence

| Time | Section | What to Show |
| :--- | :--- | :--- |
| **0:00–1:00** | **Dashboard (`/`)** | Show `API: Connected` and `DB: Connected` badges in the header, summary cards, and recent events table. |
| **1:00–2:30** | **Video Monitoring (`/monitoring`)** | Show the 3 detector modes (`COCO`, `NAZAR Vehicle Detector`, `NAZAR Combined Detector`). Upload `video95.MOV` with `COCO` (or `Combined` if `NAZAR_VEHICLE_MODEL_PATH` & `NAZAR_PEDESTRIAN_MODEL_PATH` are set in `.env`), show `202 Accepted`, job ID, and live polling to `Completed` (`300 / 420` frames). |
| **2:30–3:45** | **Risk Events (`/events`)** | Filter by `risk_level` and `status`, open **Details** for an event, show `prototype_disclaimer`, and update status (`detected` → `active` → `resolved`). |
| **3:45–4:45** | **Analytics (`/analytics`)** | Show backend-provided `Risk-Level Distribution`, `Event Status Distribution`, and client-calculated `Event Trends Over Time`. |
| **4:45–5:30** | **Camera Locations & Settings** | Show `Camera Locations` (explicitly labelled **Demo Data**) and `Settings` (`API Base URL`). |
| **5:30–6:30** | **Offline Annotated Assets** | Optionally show pre-rendered `D:\NAZAR-DATA\eval_video_samples\m108_combined_validation\video95_combined_annotated.mp4` and `m109a_idd_simulation\` pedestrian+vehicle samples. |

---

## 4. Expected Results (From Verified Runs)

- **Live Browser Upload (`M11.1`, `video95.MOV`, `coco`):** `POST /api/videos/upload?detector_type=coco` → `202 Accepted`, `300 / 420` frames processed, `Completed` (`100%`), `0` console errors.
- **Full Combined Video Run (`M10.8`, `video95.MOV`, `combined`):** `420` frames processed, `4,312` tracked vehicle detections, `0` pedestrian detections (vehicle-only clip), `34` unique track IDs, `705` risk events (`unknown: 69`, `low: 515`, `medium: 51`, `high: 70`), `MongoRiskEventRepository` verified.
- **Independent Image-Level Pedestrian Validation (`M10.9A`, IDD `val`):** `500` images, `860` GT pedestrians, `190` predicted pedestrians, `1,363` predicted vehicles.
- **Backend CPU Test Suite:** `86 passed` (mocked detector/DB + unit/integration tests).

---

## 5. Known Limitations

- **No genuine pedestrian-containing continuous video validated** (`video95.MOV` contains vehicles only).
- **Camera Locations** uses explicitly labelled demo data.
- **Default `VideoProcessingConfig`** caps browser uploads at `300` frames (`300 / 420` in M11.1).
- **Image-space prototype:** Proximity and TTC are in pixels, not calibrated real-world meters/kmh.

---

## 6. Troubleshooting

- **`DB: Unavailable`:** Check `ai-engine/.env` has valid `NAZAR_MONGODB_URI` and Atlas Network Access allows your IP.
- **`400 Vehicle/Combined detector model is not configured`:** Set `NAZAR_VEHICLE_MODEL_PATH` and `NAZAR_PEDESTRIAN_MODEL_PATH` in `ai-engine/.env` and restart Uvicorn.
- **CORS errors:** Ensure frontend is opened on `http://127.0.0.1:5173` or `http://localhost:5173`.
