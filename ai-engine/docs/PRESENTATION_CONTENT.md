# NAZAR — Hackathon Presentation Content & Speaker Notes (12 Slides)

## Slide 1: Title & Team Introduction
- **Title:** NAZAR — Near-miss Analytics and Zone-based Alert Response
- **Subtitle:** Road Safety Hackathon 2027 | Theme: Protecting Two-Wheeler Riders and Pedestrians
- **Speaker Notes:** Introduce NAZAR as an AI-powered road-safety monitoring prototype for Indian traffic environments.

## Slide 2: Indian Road Safety Problem
- Unstructured, mixed traffic (cars, buses, trucks, two-wheelers, three-wheelers, pedestrians) at busy junctions and bus stops.
- Large vehicles obstruct visibility, creating near-miss risks.

## Slide 3: Existing System Gaps
- Standard CCTV is passive (post-incident review only).
- Pretrained COCO models miss Indian classes (`three_wheeler` = `0.000` AP50) and struggle on dense mixed traffic (`0.3023` mAP50 on `uvh26_test`).

## Slide 4: NAZAR Proposed Solution
- Explicit 3-mode detection (`COCO`, `Vehicle`, `Combined`), persistent ByteTrack tracking, image-space movement & TTC risk analytics, MongoDB persistence, and a React monitoring dashboard.

## Slide 5: System Architecture
- **Pipeline:** `Video Input → Combined Detection → ByteTrack → Movement Analysis → Risk Analytics → Event Management → FastAPI → MongoDB → React Dashboard`

## Slide 6: Vehicle & Pedestrian AI Detection
- **Vehicle Model (UVH-26 5K):** 7 classes (`0–6`), `imgsz=1280`, `conf=0.25`.
- **Pedestrian Model (IDD Pilot, 2,000 train / 500 val):** 1 class (`7: pedestrian`), `imgsz=640`, `conf=0.15`.
- Separately trained and combined at inference time to prevent class-ID collisions.

## Slide 7: ByteTrack Tracking & Movement Analysis
- Ultralytics `BYTETracker` maintains persistent IDs, `new`/`active`/`lost` states, and configurable history.
- `MovementAnalyzer` computes pixel displacement, timestamp-guarded pixel velocity, direction, and sudden direction changes.

## Slide 8: Risk Analytics, TTC & Event Lifecycle
- Image-space proximity, trajectory segment intersection, and relative-motion TTC (with explicit `unavailable`/`unknown` states).
- Simple proximity alone is never escalated to high risk; per-pair cooldown prevents duplicate alerts.
- `RiskEventManager` tracks `detected` → `active` → `resolved` states in MongoDB Atlas.

## Slide 9: Dashboard & Live Demonstration
- React + Vite + Tailwind CSS dark monitoring dashboard (`/`, `/monitoring`, `/events`, `/analytics`, `/cameras`, `/settings`).
- Live upload (`POST /api/videos/upload?detector_type=...`), polling, risk event filtering/status updates, and real analytics.
- *Note:* `Camera Locations` uses explicitly labelled demo data.

## Slide 10: Verified Model Evaluation & Performance Results
- **Vehicle Independent Test (500 images, `uvh26_test`):** mAP50 `0.7508`, mAP50-95 `0.6372`, Precision `0.8014`, Recall `0.7509`.
- **Pedestrian Validation (500 IDD `val` images, `conf=0.15`):** Precision `0.6719`, Recall `0.3977`, F1 `0.4996`, mAP50 `0.3637`.
- **Combined Vehicle-Only Video (`video95.MOV`, 420 frames):** `4,312` vehicle detections, `0` pedestrian detections (clip contains no pedestrians).
- **Independent IDD Image-Level Pipeline Test (500 images):** `860` GT pedestrians, `190` pedestrian predictions.
- **System:** `86` backend CPU tests passed, MongoDB Atlas verified, frontend production build succeeded.

## Slide 11: Limitations, Privacy & Future Scope
- **Limitations:** Image-space prototype (not validated accident prediction), no genuine pedestrian-containing continuous video validated yet, `Camera Locations` is demo data.
- **Privacy:** No face recognition or license-plate OCR; no video blobs stored in MongoDB.
- **Future Scope:** Licensed pedestrian-containing video validation, higher-resolution pedestrian training, camera homography calibration.

## Slide 12: Conclusion & Key Innovation
- Modular, end-to-end Indian road-safety prototype combining dual-model 8-class detection, ByteTrack, TTC/conflict analytics, MongoDB Atlas, and React.
