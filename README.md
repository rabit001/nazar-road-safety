# NAZAR

### Near-miss Analytics and Zone-based Alert Response

**An AI-assisted road-safety monitoring prototype for analysing traffic video and surfacing potentially risky road-user interactions.**

NAZAR detects and tracks road users, analyses their image-space movement, and organises potential risk events for review through a web-based dashboard.

| Project information | Details |
|---|---|
| Hackathon theme | Protecting Two-Wheeler Riders and Pedestrians |
| Development stage | Working software prototype |
| Project ownership | Individually developed |
| Developer | Rabit Mansuri |
| Primary workflow | Video analysis, object tracking, risk-event review |

> **Prototype boundary:** NAZAR's risk analytics are image-space estimates, not validated accident predictions. Distances and velocities are calculated in pixels without camera calibration. The prototype has not demonstrated a measured reduction in crashes or injuries.

---

## Contents

- [Hackathon Submission](#hackathon-submission)
- [1. Theme and Problem](#1-theme-and-problem)
- [2. Solution Overview](#2-solution-overview)
- [3. System Workflow and Architecture](#3-system-workflow-and-architecture)
- [4. Setup and Run](#4-setup-and-run)
- [5. Data, Models, and Components](#5-data-models-and-components)
- [6. Results, Tests, and Limitations](#6-results-tests-and-current-limitations)
- [7. Demo and Pitch](#7-demo-and-pitch)
- [8. Individual Contribution](#8-individual-contribution)
- [Repository Structure](#repository-structure)
- [Further Technical Notes](#further-technical-notes)
- [Technical Documentation](#technical-documentation)

---

## Hackathon Submission

| Submission item | Link / status |
|---|---|
| Idea Submission (Card 01) | Available in the [Google Drive submission folder](https://drive.google.com/drive/folders/14GR_WPBmw7mL7BrCiaX8rmEJmaHU17e7?usp=sharing) |
| Proof of Concept repository ZIP (Card 02) | [Google Drive submission folder](https://drive.google.com/drive/folders/14GR_WPBmw7mL7BrCiaX8rmEJmaHU17e7?usp=sharing) |
| Final working demo (Card 03) | [Watch demo video](https://drive.google.com/file/d/1t-7GNXuqfaNKyXDzyJ7sO-Iq2_MVn7Wg/view?usp=sharing) |
| Pitch deck (Card 04) | [View pitch deck PDF](https://drive.google.com/file/d/1lC_myhmKfUcC4QvcU1vgyts7zbTobgos/view?usp=sharing) |

The final demo video is **1 minute 58 seconds (118 seconds)**, within the two-minute limit. The Drive folder is the central location for the submission files.

---

## Proof of Concept (PoC)

## 1. Theme and Problem

NAZAR addresses the **Protecting Two-Wheeler Riders and Pedestrians** theme.

At busy bus stops, junctions, and other dense urban road locations, pedestrians and two-wheelers share limited road space with three-wheelers, buses, trucks, and other vehicles. Large vehicles, congestion, and occlusion can make vulnerable road users harder to observe. Conventional CCTV footage is largely passive; manually reviewing long recordings to identify potentially dangerous interactions is time-consuming.

NAZAR is designed to help turn traffic video into structured detection, tracking, and risk-event information that can be reviewed by a human operator.

## 2. Solution Overview

NAZAR is a video-based road-scene monitoring prototype for traffic-safety teams, researchers, and future pilot operators.

It provides:
- Vehicle and pedestrian detection through selectable detector modes.
- Multi-object tracking to maintain object identities across video frames.
- Movement and trajectory analysis.
- Prototype proximity, trajectory-conflict, and relative-motion TTC indicators.
- Risk-event lifecycle management and persistent storage.
- A web dashboard for uploading videos, monitoring processing jobs, and reviewing events.

NAZAR is a decision-support prototype. It does not autonomously control traffic, issue certified safety warnings, or establish that a crash will occur.

## 3. System Workflow and Architecture

### Processing pipeline

`Video Input → Frame Extraction → Object Detection → ByteTrack Tracking → Movement & Trajectory Analysis → Proximity / TTC / Conflict Analysis → Risk Event Management → MongoDB Persistence → FastAPI → React Dashboard`

### Main components

| Component | Responsibility |
|---|---|
| YOLOv8s detectors | Detect road users in video frames |
| ByteTrack | Associate detections across frames and maintain track identities |
| Movement and trajectory analysis | Estimate image-space displacement, direction, and pixel velocity |
| Risk analytics | Calculate image-space proximity and trajectory/TTC indicators |
| FastAPI backend | Expose health, event, upload, and video-job APIs |
| MongoDB layer | Persist risk events and video-job records when configured |
| React dashboard | Provide video upload, job progress, event review, and analytics views |

### Detector modes

- `coco`: standard COCO detector; default mode.
- `vehicle`: seven-class vehicle detector trained on the full UVH-26 training split (21,349 images). This mode does not detect pedestrians.
- `combined`: runs the vehicle detector and the separately trained IDD pedestrian detector independently at inference time. The vehicle and pedestrian models remain separate checkpoints.

The combined detector uses these canonical class IDs:

| ID | Class | Model source |
|---:|---|---|
| 0 | car | UVH-26 vehicle model |
| 1 | bus | UVH-26 vehicle model |
| 2 | truck | UVH-26 vehicle model |
| 3 | three_wheeler | UVH-26 vehicle model |
| 4 | two_wheeler | UVH-26 vehicle model |
| 5 | bicycle | UVH-26 vehicle model |
| 6 | other_vehicle | UVH-26 vehicle model |
| 7 | pedestrian | IDD pedestrian pilot model |

The models are separately trained checkpoints; the combined mode runs both models at inference time rather than merging their weights.

## 4. Setup and Run

### Requirements

- Windows, macOS, or Linux
- Python **3.12** (recommended project runtime)
- Node.js LTS and npm
- Git
- MongoDB (optional for a local demonstration; an in-memory fallback is available)
- Custom `.pt` checkpoints for the `vehicle` and `combined` detector modes

### 4.1 Clone the repository

```powershell
git clone https://github.com/rabit001/nazar-road-safety.git
cd nazar-road-safety
```

### 4.2 Configure and install the backend

Run these commands from the repository root in PowerShell:

```powershell
cd ai-engine
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks virtual-environment activation, use the interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4.3 Configure backend environment variables

Edit `ai-engine/.env`:

| Variable | Purpose |
|---|---|
| `NAZAR_MONGODB_URI` | MongoDB connection URI. Leave unset to use the in-memory fallback. |
| `NAZAR_MONGODB_DB` | Database name; default: `nazar`. |
| `NAZAR_MONGODB_COLLECTION` | Risk-event collection; default: `risk_events`. |
| `NAZAR_MONGODB_JOB_COLLECTION` | Video-job collection; default: `video_jobs`. |
| `NAZAR_MONGODB_TIMEOUT_MS` | MongoDB server-selection timeout; default: `2000`. |
| `NAZAR_VEHICLE_MODEL_PATH` | Absolute local path to the seven-class vehicle `.pt` checkpoint. |
| `NAZAR_PEDESTRIAN_MODEL_PATH` | Absolute local path to the one-class pedestrian `.pt` checkpoint. |

The example file leaves `NAZAR_MONGODB_URI` commented out by default, so a basic local run uses in-memory repositories. To enable persistent event and video-job storage, uncomment the URI and set it to a reachable MongoDB instance. Replace model-path placeholders with paths that exist on the machine running the backend. Do not commit `.env`, database credentials, or private connection strings.

### 4.4 Obtain and configure model checkpoints

The custom trained checkpoints are **not stored in this Git repository**. They are large binary artifacts and must be supplied separately to run the custom detector modes. The repository documents the expected environment-variable interface, but does not currently provide a verified public checkpoint download URL.

- Vehicle detector: trained seven-class UVH-26 checkpoint.
- Pedestrian detector: one-class IDD pedestrian pilot checkpoint.
- Set `NAZAR_VEHICLE_MODEL_PATH` and `NAZAR_PEDESTRIAN_MODEL_PATH` to the corresponding absolute paths in `ai-engine/.env`.
- The `coco` detector mode is the default; custom `vehicle` and `combined` modes require their respective checkpoint files.
- If checkpoint files are not included in the separately shared PoC ZIP, request the matching files from the project author. Do not substitute unrelated weights and assume equivalent results.

### 4.5 Configure and install the frontend

Open a second PowerShell terminal from the repository root:

```powershell
cd frontend
Copy-Item .env.example .env
npm ci
```

The frontend environment variable is:

- `VITE_API_BASE_URL` — backend base URL; default: `http://localhost:8000`.

### 4.6 Run the application

**Terminal 1 — backend**, from `ai-engine`:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — frontend**, from `frontend`:

```powershell
npm run dev -- --host 127.0.0.1 --port 5173
```

Open the local URL printed by Vite (normally `http://127.0.0.1:5173`). The dashboard communicates with the backend using `VITE_API_BASE_URL`.

### 4.7 Verify the local setup

- Open `http://127.0.0.1:8000/api/health` and confirm that the API responds.
- Open the frontend URL and confirm that the dashboard loads.
- Upload a permitted local traffic video in a supported format (`.mp4`, `.avi`, `.mov`, or `.mkv`).
- Select `coco` for the default detector, or select a custom mode only after configuring the required checkpoint files.
- Check the video-job status and results in the dashboard/API.

**Sample input data:** The public Git repository does not currently contain a ready-to-run sample traffic video or the original training datasets. For a reproducible smoke test, provide your own short, legally usable traffic clip in a supported format. Do not upload private CCTV footage or identifiable personal data without the necessary permissions. The demo recording linked below is a presentation artifact, not a downloadable test fixture.

**MongoDB:** MongoDB is optional for a basic local run. If using persistence, configure a valid `NAZAR_MONGODB_URI` in `ai-engine/.env` and ensure the database is reachable before starting the backend.
### Main API routes

| Method and route | Purpose |
|---|---|
| `GET /` | Service metadata |
| `GET /api/health` | API and database health |
| `GET /api/events` | Filtered, paginated risk events |
| `GET /api/events/summary` | Aggregate event counts |
| `GET /api/events/{event_id}` | Event details |
| `PATCH /api/events/{event_id}/status` | Update event lifecycle status |
| `POST /api/videos/upload?detector_type=coco|vehicle|combined` | Upload a video for processing |
| `GET /api/videos/jobs` | List video jobs |
| `GET /api/videos/jobs/{job_id}` | Read job status and progress |
| `GET /api/videos/jobs/{job_id}/results` | Read completed job results |
| `POST /api/videos/jobs/{job_id}/retry` | Retry a failed job |

Supported upload extensions are `.mp4`, `.avi`, `.mov`, and `.mkv`; the configured upload-size limit is 100 MB.

## 5. Data, Models, and Components

### Datasets

- **UVH-26:** The seven-class vehicle model was trained using the full official training split (21,349 images) and evaluated on the official validation split (5,297 images). The dataset contains 26,646 images across its official train/validation splits and is released under CC BY 4.0; attribution is required. [UVH-26 dataset](https://huggingface.co/datasets/iisc-aim/UVH-26).
- **India Driving Dataset (IDD):** The pedestrian model was trained using the official training split (31,569 images) and evaluated using the official validation split (10,225 images); the official test split (4,794 images) was kept separate. The model maps the `person` annotation to the pedestrian class. IDD data is subject to IIIT Hyderabad's academic/non-commercial EULA. Commercial use and redistribution require permission under the applicable terms. [IDD official website](https://idd.insaan.iiit.ac.in/).
- **COCO:** Used by the standard COCO detector mode.

Raw and processed training datasets and custom model weights are maintained outside the Git repository. The repository contains training/evaluation scripts, not a self-contained copy of the datasets or trained binary checkpoints. A reviewer needs separately supplied checkpoint files to reproduce the custom vehicle and combined detector modes. Do not redistribute IDD-derived data or weights beyond the applicable academic/non-commercial terms. The full UVH-26 and IDD training/validation counts and model metrics below describe the recorded training and evaluation runs; they do not imply that datasets or checkpoints are included in this source repository.

### Software components

Python, Ultralytics YOLOv8s, OpenCV, NumPy, FastAPI, Pydantic, PyMongo, Pytest, React, Vite, Tailwind CSS, React Router, Axios, Recharts, and Lucide React.

### Cost and deployment assumptions

This submission is a software prototype and does not include a purchased camera, edge device, or a field installation. No verified bill of materials or vendor quotation has been established, so a deployment cost is **not claimed**. A real pilot would need a compatible video source or CCTV feed, compute sized for the chosen models, storage/network capacity, and deployment/maintenance effort. These costs must be estimated with local hardware and infrastructure quotations before adoption.

### Licensing note

Ultralytics is distributed under AGPL-3.0, with separate licensing implications for proprietary or commercial network deployment. Review the applicable Ultralytics terms and obtain any required commercial licence before such deployment.

## 6. Results, Tests, and Current Limitations

### Recorded model validation and engineering results

The following are recorded offline evaluation and engineering results. They are not field-validated road-safety outcomes, calibrated speed measurements, or evidence of crash reduction.

**Seven-class vehicle detector (UVH-26)**

| Evaluation | Precision | Recall | F1 | mAP@0.50 | mAP@0.50:0.95 |
|---|---:|---:|---:|---:|---:|
| Official validation split (5,297 images; 63,497 instances) | 0.8395 | 0.7900 | 0.8140 | 0.8016 | 0.6908 |
| Independent 500-image test | 0.8338 | 0.7686 | 0.7999 | 0.7870 | 0.6793 |

Per-class mAP@0.50 on the official UVH-26 validation split: car 0.922, bus 0.829, truck 0.678, three-wheeler 0.901, two-wheeler 0.893, bicycle 0.682, and other vehicle 0.706.

**Pedestrian detector (IDD)**

| Evaluation | Precision | Recall | F1 | mAP@0.50 | mAP@0.50:0.95 |
|---|---:|---:|---:|---:|---:|
| Official validation split (10,225 images; confidence 0.25) | 0.8292 | 0.4327 | 0.5687 | 0.4114 | 0.2551 |

The pedestrian model's validation recall is limited. It should be treated as a pilot detector, particularly for small or distant pedestrians. The independent UVH-26 test and official validation results are dataset-level metrics, not continuous-road-video or field-safety validation.

**Current engineering verification (P41–P45)**

| Check | Recorded result |
|---|---|
| Backend test suite (`pytest tests -q`) | 108 passed; 2 warnings; 8.05 seconds |
| Frontend production build (`npm ci` + `npm run build`) | Passed; 2,075 modules transformed; 2.36 seconds; 0 npm vulnerabilities |
| Latest application-code commit (P44) | `1469f0b547a35724912ed60cb79f5ba262d99162` |
| README documentation history | P48 added the optimized-release verification details; P50 corrected release and commit references. |
| Optimized release candidate ZIP (P43) | `NAZAR_P43_Optimized_Release_Candidate.zip`; 147 files; 221,627 bytes; SHA-256 `66D85CA8B371809B931F26260E43F9BDCD7F794C82FA107315381C4511D7070E` |

The original P30 release remains historical, and P43 is the optimized release candidate.

**Optimized event persistence architecture (P41)**

- `RiskEventManager` tracks dirty event IDs (`_last_dirty_ids` / `get_last_dirty_events()`) for newly created, materially updated, or newly resolved events.
- `TrafficAnalyticsPipeline` persists only dirty events rather than rewriting unchanged retained events on every frame, and retains `_pending_persist_ids` for retry after `DatabaseUnavailableError`.
- In an isolated 11-frame regression test (`test_p41_pipeline_skips_unchanged_events_on_repository`), this reduced `save_event` calls from 11 to 2 (1 create + 1 resolve).

**Verified E2E & browser demo results (P42 & P45)**

- **P42 E2E (`CombinedDetector`, `POST /api/videos/upload?detector_type=combined`):** Processed 300 frames of `14365420-hd_1920_1080_60fps.mp4` in 198.57 seconds (`job_2ffab32c5d3c`, MongoDB persistence verified), generating 773 prototype heuristic risk events (`Low: 457`, `High: 174`, `Medium: 82`, `Unknown: 60` — not confirmed accidents).
- **P45 Browser Rehearsal:** All six dashboard pages (`Dashboard`, `Video Monitoring`, `Risk Events`, `Analytics`, `Camera Locations`, `Settings`) rendered with 3 populated analytics charts, zero browser console errors, and zero HTTP 4xx/5xx API errors. `Camera Locations` uses explicitly labelled demo data, not live CCTV.

### Test commands

Backend CPU tests:

```powershell
cd ai-engine
.\.venv\Scripts\python.exe -m pytest -q
```

Frontend production build:

```powershell
cd frontend
npm run build
```

### Known limitations and failure conditions

- Risk distances and velocities are image-space pixel estimates. Without camera calibration, they are not real-world distances or speeds.
- TTC and risk labels are heuristic indicators; they are not validated crash predictions.
- The continuous real-video example cited above contains vehicles only. It does not establish pedestrian detection performance on continuous road footage.
- The IDD pedestrian model is a pilot model and has limitations, particularly for small or distant pedestrians.
- The frontend Camera Locations view uses labelled demo data, not connected live camera feeds.
- The default video-processing configuration caps processing at 300 frames per upload; the cited 420-frame upload therefore processed 300 frames.
- A failed-job retry was covered by backend API tests but was not triggered in the cited live browser run.
- A field pilot, calibrated camera geometry, broader pedestrian-containing video validation, and independent safety evaluation are still required.

## 7. Demo and Pitch

- **Working product demonstration:** [Watch the final 1:58 demo video](https://drive.google.com/file/d/1t-7GNXuqfaNKyXDzyJ7sO-Iq2_MVn7Wg/view?usp=sharing)
- **Pitch deck:** [Open the NAZAR pitch deck PDF](https://drive.google.com/file/d/1lC_myhmKfUcC4QvcU1vgyts7zbTobgos/view?usp=sharing)
- **Submission folder:** [Open the Google Drive folder](https://drive.google.com/drive/folders/14GR_WPBmw7mL7BrCiaX8rmEJmaHU17e7?usp=sharing)
- **Source repository:** [rabit001/nazar-road-safety](https://github.com/rabit001/nazar-road-safety)

The Drive folder is intended to contain the submission documents and the repository ZIP for the PoC. Evaluator access should be checked by opening each shared link in a private/incognito browser window. The P43 optimized release candidate was verified before the P47/P48/P50 README updates. Generate and verify a refreshed ZIP containing this README revision before uploading the final archive; do not treat the historical P43 checksum above as the checksum of a newer archive.

## 8. Individual Contribution

**NAZAR is an individually developed project.**

**Rabit Mansuri — Individual Developer**

The project was independently conceptualized, designed, implemented, tested, and documented by Rabit Mansuri. Individual work covered the AI detection and tracking pipeline, vehicle and pedestrian model integration, movement and risk analytics, FastAPI backend, MongoDB integration, React dashboard, testing, technical documentation, and hackathon submission materials.

---

## Repository Structure

- `ai-engine/` — Detection, tracking, movement/risk analytics, processing pipeline, MongoDB layer, FastAPI application, and CPU tests.
- `frontend/` — React monitoring dashboard.
- `ai-engine/docs/` — Technical documentation and dataset/model audits.
- `ai-engine/scripts/` — Dataset audit tooling.

## Technical Documentation

- [System architecture](docs/architecture.md)
- [Datasets, attribution, and software references](docs/references.md)
- [Testing and validation guide](docs/testing.md)

## Further Technical Notes

NAZAR stores risk-event records and lightweight frame-evidence references; video blobs are not stored in MongoDB. The backend supports MongoDB repositories and in-memory fallbacks. Video-job records persist when MongoDB is configured, but interrupted jobs are not automatically resumed after a backend restart.

For deployment beyond a controlled prototype, complete dataset/model licence review, camera calibration, privacy and retention review, continuous pedestrian-video testing, and a supervised field pilot before relying on risk outputs operationally.
