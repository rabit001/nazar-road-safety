# NAZAR — Road Safety Intelligence System

NAZAR is an AI-powered road-safety monitoring prototype focused on detecting, tracking, and analyzing potentially dangerous interactions between vehicles and pedestrians in Indian road-scene environments (Road Safety Hackathon 2027 — *Protecting Two-Wheeler Riders and Pedestrians*).

> **Prototype Disclaimer:** NAZAR's risk analytics module is a **prototype image-space risk estimator**, not a validated accident-prediction system. All distances and velocities are computed in image-space pixels without camera calibration, and no claims of real-world accident reduction are made.

---

## Problem Statement

At busy bus stops and urban junctions, pedestrians, two-wheelers, three-wheelers, and heavy vehicles interact in dense, unstructured traffic. Large vehicles can obstruct visibility, creating near-miss risks that traditional static cameras do not automatically surface or quantify.

## Proposed Solution

NAZAR processes traffic video through a modular pipeline:

`Video Input → Frame Extraction → Object Detection → ByteTrack Tracking → Movement & Trajectory Analysis → Proximity / TTC / Conflict Analysis → Risk Event Management → MongoDB Persistence → FastAPI + React Dashboard`

---

## Key Features

- **Three Explicit Detector Modes:** `coco` (default), `vehicle` (7-class Indian traffic), and `combined` (8-class vehicles + pedestrians).
- **Persistent Multi-Object Tracking:** Ultralytics `BYTETracker` with configurable track history, center-point tracking, `new`/`active`/`lost` states, and expiration cleanup.
- **Movement & Trajectory Estimation:** Pixel displacement, timestamp-guarded pixel velocity, movement direction, stationary detection, and sudden direction-change detection.
- **Prototype Near-Miss Risk Analytics:** Image-space proximity, trajectory segment intersection, relative-motion Time-to-Collision (TTC) with explicit `unavailable`/`unknown` states, and per-pair cooldown suppression.
- **Event Lifecycle & MongoDB Persistence:** `detected`/`active`/`resolved` states, lightweight frame evidence references (no video blobs in MongoDB), filtering, pagination, and summary aggregation.
- **React Monitoring Dashboard:** Dark-themed UI with live API/DB health badges, video upload & job polling, risk event management, and real-data analytics.

---

## Detector Modes & Canonical Class IDs

NAZAR's `CombinedDetector` runs two **separately trained** YOLOv8s models at inference time without merging or modifying either checkpoint:

1. **COCO Detector (`detector_type=coco`, default):** Standard YOLOv8s COCO classes (`person`, `bicycle`, `car`, `motorcycle`, `bus`, `truck`).
2. **NAZAR Vehicle Detector (`detector_type=vehicle`):** 7-class vehicle-only model trained on UVH-26 (5K subset). Does **not** provide pedestrian detection.
3. **NAZAR Combined Detector (`detector_type=combined`):** Runs `VehicleDetector` (`0–6`) and the IDD-trained pedestrian model (`7`) independently at inference time:

| Class ID | Class Name | Source Model |
| :---: | :--- | :--- |
| `0` | `car` | Vehicle YOLOv8s (UVH-26 5K) |
| `1` | `bus` | Vehicle YOLOv8s (UVH-26 5K) |
| `2` | `truck` | Vehicle YOLOv8s (UVH-26 5K) |
| `3` | `three_wheeler` | Vehicle YOLOv8s (UVH-26 5K) |
| `4` | `two_wheeler` | Vehicle YOLOv8s (UVH-26 5K) |
| `5` | `bicycle` | Vehicle YOLOv8s (UVH-26 5K) |
| `6` | `other_vehicle` | Vehicle YOLOv8s (UVH-26 5K) |
| `7` | `pedestrian` | Pedestrian YOLOv8s (IDD Pilot) |

---

## Technology Stack

- **AI Engine & Backend:** Python 3.12, Ultralytics YOLOv8s, OpenCV, NumPy, FastAPI, Pydantic, PyMongo, Pytest
- **Database:** MongoDB Atlas (with `InMemoryRiskEventRepository` / `InMemoryVideoJobRepository` fallbacks)
- **Frontend:** React 18, Vite 6, Tailwind CSS v4, React Router, Axios, Recharts, Lucide React

---

## Repository Structure

- `ai-engine/` — Detection, tracking, movement/risk analytics, pipeline, MongoDB layer, FastAPI app, and CPU tests
- `frontend/` — React monitoring dashboard
- `ai-engine/docs/` — Technical documentation (`VEHICLE_DETECTOR.md`, `PEDESTRIAN_DATASET_AUDIT.md`)
- `ai-engine/scripts/` — Dataset audit tooling (`audit_pedestrian_dataset.py`)

---

## Setup & Startup

### 1. Environment Variables

Copy `ai-engine/.env.example` to `ai-engine/.env` and `frontend/.env.example` to `frontend/.env`:

- **Backend (`ai-engine/.env`):**
  - `NAZAR_MONGODB_URI` — MongoDB Atlas connection string (leave unset for in-memory fallback)
  - `NAZAR_MONGODB_DB` — Database name (default: `nazar`)
  - `NAZAR_MONGODB_COLLECTION` — Collection name (default: `risk_events`)
  - `NAZAR_MONGODB_TIMEOUT_MS` — Server selection timeout in ms (default: `2000`)
  - `NAZAR_VEHICLE_MODEL_PATH` — Local path to 7-class vehicle `best.pt`
  - `NAZAR_PEDESTRIAN_MODEL_PATH` — Local path to 1-class pedestrian `best.pt`
- **Frontend (`frontend/.env`):**
  - `VITE_API_BASE_URL` — Backend URL (default: `http://localhost:8000`)

### 2. Backend Startup (`ai-engine/`)

```powershell
cd ai-engine
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 3. Frontend Startup (`frontend/`)

```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

---

## API Endpoint Overview

- `GET /` — Service metadata
- `GET /api/health` — API health and MongoDB connectivity (`connected` / `unavailable`)
- `GET /api/events` — Paginated, filtered risk events (`start_timestamp`, `end_timestamp`, `risk_level`, `status`, `object_class`, `page`, `page_size`)
- `GET /api/events/summary` — Aggregate counts by risk level, status, and object class
- `GET /api/events/{event_id}` — Full event details
- `PATCH /api/events/{event_id}/status` — Update event status (`detected`, `active`, `resolved`)
- `POST /api/videos/upload?detector_type=coco|vehicle|combined` — Upload video (`.mp4`, `.avi`, `.mov`, `.mkv`, max 100 MB) for background processing
- `GET /api/videos/jobs` — Paginated video job history
- `GET /api/videos/jobs/{job_id}` — Job status and progress
- `GET /api/videos/jobs/{job_id}/results` — Completed job summary and detected risk events
- `POST /api/videos/jobs/{job_id}/retry` — Retry a failed job

---

## Testing & Build

```powershell
# Backend CPU test suite (mocked model/DB tests + unit/integration tests)
cd ai-engine
.\.venv\Scripts\python.exe -m pytest -q

# Frontend production build
cd frontend
npm run build
```

---

## Verified Metrics & Validation Summary

- **Backend CPU Test Suite:** **86 passed** (latest complete CPU suite covering tracking, movement, risk, event management, repository, pipeline, video API, and mocked/API integration).
- **Real Video Validation (`M10.8`, `video95.MOV`, `CombinedDetector`):** `420` frames processed, `4,312` tracked vehicle detections, `0` pedestrian detections (vehicle-only clip), `34` unique track IDs, `705` risk events (`unknown: 69`, `low: 515`, `medium: 51`, `high: 70`), `MongoRiskEventRepository` verified.
- **Independent Image-Level Validation (`M10.9A`, IDD `val`, `CombinedDetector`):** `500` independent images processed, `860` ground-truth pedestrians, `190` predicted pedestrians, `1,363` predicted vehicles, `44.4 ms` avg processing time/image (GPU).
- **Live Browser Upload (`M11.1`, `video95.MOV`, `coco`):** `POST /api/videos/upload?detector_type=coco` → `202 Accepted`, `300 / 420` frames processed (default `max_frames_to_process=300`), job reached `completed` (`100%`) with `0` console errors.

---

## Dataset Attribution & Licensing

- **UVH-26 (Vehicle Model):** Used for the 7-class vehicle detector; raw/processed datasets are stored outside Git.
- **India Driving Dataset (IDD) Detection (`https://idd.insaan.iiit.ac.in/`):** Used for the 1-class pedestrian pilot model under IIIT Hyderabad's academic/non-commercial EULA.
- **Ultralytics:** Distributed under AGPL-3.0 (commercial licensing required for proprietary/networked commercial deployment).

---

## Current Prototype Limitations

- No genuine pedestrian-containing continuous Indian traffic video has been validated yet (`video95.MOV` contains vehicles only).
- `Camera Locations` in the frontend displays explicitly labelled demo data.
- Live browser retry of a failed job was not triggered in M11.1 (covered by backend API tests).
- Default `VideoProcessingConfig` caps processing at `300` frames per upload (`300 / 420` frames processed in M11.1).
- Risk analytics operate in image-space pixels only and are **not** a validated accident-prediction system.
