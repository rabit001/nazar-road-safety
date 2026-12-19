# NAZAR — Final 2-Minute Judge-Ready Demo Script

**Total Duration:** 2:00 (120 seconds)
**Target Pace:** ~135–145 words/minute (~275 spoken words total)
**Repository:** `https://github.com/rabit001/nazar-road-safety`

---

## 0:00–0:20 — Problem (20s)

- **Screen:** Dashboard (`/`) or `video95.MOV` preview frame
- **Action:** Show the NAZAR Dashboard overview and introduce the urban road-safety challenge.
- **Spoken Script:**
  > "Around urban bus stops and junctions in India, buses, two-wheelers, three-wheelers, cars, and pedestrians share narrow, unstructured lanes. Traditional CCTV only records incidents after they happen. We built **NAZAR**—a prototype road-safety analytics platform that detects traffic participants, tracks movement, and flags potential near-miss risk events."

---

## 0:20–0:50 — Detection (30s)

- **Screen:** Video Monitoring (`/monitoring`)
- **Action:** Open the detector dropdown showing **COCO Detector** (default), **NAZAR Vehicle Detector**, and **NAZAR Combined Detector (Vehicles + Pedestrians)**.
- **Spoken Script:**
  > "NAZAR supports three explicit detector modes: default COCO, a 7-class Indian Vehicle Detector trained on UVH-26, and our **Combined Detector**—which runs the vehicle model alongside a separate IDD-trained pedestrian model across 8 canonical classes: car, bus, truck, three-wheeler, two-wheeler, bicycle, other vehicle, and pedestrian. Our pedestrian model is an initial 2,000-image pilot with 0.3977 validation recall, so we treat it as an early prototype."

---

## 0:50–1:20 — Tracking and Risk Analysis (30s)

- **Screen:** Risk Events (`/events`) — open an event detail modal
- **Action:** Click a `high` or `medium` risk event to show `track_id_a`, `track_id_b`, `ttc_seconds`, `center_distance_px`, and the prototype disclaimer.
- **Spoken Script:**
  > "Detections pass into **ByteTrack** to maintain persistent tracking IDs and estimate pixel-space trajectories. Our risk analyzer separates simple proximity alerts from higher-risk approaching events using Time-to-Collision estimates when relative motion is valid. This is an image-space prototype—not a calibrated, validated accident-prediction system."

---

## 1:20–1:45 — Dashboard and Event Management (25s)

- **Screen:** Video Monitoring (`/monitoring`) -> Analytics (`/analytics`)
- **Action:** Show the persisted `combined` job (`300` processed frames out of `420` due to the default 300-frame upload cap) and switch to Analytics to show risk-level and status distributions backed by MongoDB Atlas.
- **Spoken Script:**
  > "Users upload video through the FastAPI backend, which processes frames in the background—capped at 300 frames per upload by default—and persists both job state and risk events in MongoDB Atlas. Operators can filter events, update statuses, and review live risk distributions on the Analytics page."

---

## 1:45–2:00 — Impact and Next Steps (15s)

- **Screen:** Dashboard (`/`)
- **Action:** Return to the main Dashboard summary.
- **Spoken Script:**
  > "NAZAR is designed to help traffic authorities identify high-risk corridors and prioritize safety interventions. Next, we aim to expand pedestrian training data, add camera calibration for real-world speeds, and validate on continuous pedestrian-heavy video. Thank you."
