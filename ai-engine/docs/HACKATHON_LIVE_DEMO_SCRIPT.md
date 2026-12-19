# NAZAR — 7-Minute Live Demo Script & Presenter Narration

> **Demo Rule:** Never claim validated real-world accident prediction or proven accident reduction. Clearly state that `video95.MOV` is vehicle-only, pedestrian validation is image-level on IDD `val`, and `Camera Locations` uses demo data.

---

## Pre-Demo Checklist (Before Judges Arrive)
- Backend running on `http://127.0.0.1:8000` (`uvicorn app.main:app --host 127.0.0.1 --port 8000`)
- Frontend running on `http://127.0.0.1:5173` (`npm run dev -- --host 127.0.0.1 --port 5173`)
- `D:\NAZAR-DATA\videos\video95.MOV` and `D:\NAZAR-DATA\eval_video_samples\m108_combined_validation\video95_combined_annotated.mp4` ready.

---

### 1. Opening & Dashboard (`/` — 1:00)
- **Action:** Open `http://127.0.0.1:5173/`.
- **Audience Sees:** `API: Connected` and `DB: Connected` green badges in the header, 4 summary cards (`Total Risk Events`, `High Risk`, `Active Events`, `Resolved Events`), and `Recent Risk Events`.
- **Say (English):** *"Hello everyone, we are presenting NAZAR — Near-miss Analytics and Zone-based Alert Response. Our goal is to detect, track, and analyze vehicle and pedestrian interactions on Indian roads. Notice at the top right: our FastAPI backend and MongoDB Atlas database are live and connected."*
- **Hinglish tip:** *"Yeh hamara live control room hai — upar API aur MongoDB dono connected dikh rahe hain."*
- **Recovery:** If `DB: Unavailable`, run `GET http://127.0.0.1:8000/api/health` or switch to offline screenshots.

### 2. Video Monitoring & Upload (`/monitoring` — 2:00)
- **Action:** Click **Video Monitoring** in the sidebar. Open the **Detector Model** dropdown to show `COCO Detector (Default)`, `NAZAR Vehicle Detector (Vehicle-Only, no pedestrian detection)`, and `NAZAR Combined Detector (Vehicles + Pedestrians)`. Keep `COCO Detector (Default)` selected, click **Select Video**, and upload `D:\NAZAR-DATA\videos\video95.MOV`.
- **Audience Sees:** Upload progress bar, `202 Accepted` job creation, `Job ID`, live progress polling (`Frames: 300 / 420`), `Completed` (`100%`), and the job appearing in **Job History**.
- **Say (English):** *"We support three explicit detector modes: standard COCO, our 7-class Indian-traffic Vehicle Detector trained on UVH-26, and our Combined Detector which runs both our vehicle model and our IDD-trained pedestrian model independently. As soon as we upload `video95.MOV`, the backend processes frames asynchronously and polls until completion."*
- **Hinglish tip:** *"Humne vehicle aur pedestrian ke liye alag-alag models train kiye hain aur inference par combine kiya hai, taaki classes collide na hon."*
- **Recovery:** If upload stalls, click **Refresh** under **Job History** or open `video95_combined_annotated.mp4` directly.

### 3. Risk Events Management (`/events` — 1:30)
- **Action:** Click **Risk Events**. Use the **Filter by risk level** and **Filter by status** dropdowns, click **Clear Filters**, and if events exist, click **Details** and update a status (`detected` / `active` / `resolved`).
- **Audience Sees:** Summary cards, filterable event table, `prototype_disclaimer`, and status update controls.
- **Say (English):** *"Here is our Risk Events log backed by MongoDB. Every event stores track IDs, timestamps, frame range, and supporting evidence. Importantly, this is an image-space prototype risk estimator — simple proximity alone is never escalated to high risk without approaching motion or intersecting trajectories."*
- **Recovery:** If 0 events are in DB, explain that the 300-frame COCO run had 0 events, and cite the M10.8 full 420-frame Combined run (`705` events).

### 4. Real Analytics (`/analytics` — 1:00)
- **Action:** Click **Analytics** and click **Refresh**.
- **Audience Sees:** Backend-provided `Risk-Level Distribution`, `Event Status Distribution`, and client-calculated `Event Trends Over Time` (or the clear empty state if no events exist).
- **Say (English):** *"Our Analytics page pulls real summary counts from `/api/events/summary` and timestamp trends from `/api/events`. We never fabricate metrics — if no events are recorded, it clearly shows an empty state."*

### 5. Camera Locations & Settings (`/cameras`, `/settings` — 0:45)
- **Action:** Click **Camera Locations**, then **Settings**.
- **Audience Sees:** 3 explicitly labelled `(Demo Data)` camera cards on `/cameras`, and read-only `API Base URL` on `/settings`.
- **Say (English):** *"Camera Locations is currently a labelled demo view for multi-junction monitoring, and Settings shows our environment-configured API endpoint."*

### 6. Closing & Offline Evidence (`0:45`)
- **Action:** Briefly show `video95_combined_annotated.mp4` (M10.8) and one sample from `m109a_idd_simulation/` if time permits.
- **Say (English):** *"To be transparent about validation: `video95.MOV` is a vehicle-only clip where our CombinedDetector tracked 4,312 vehicle detections across 420 frames, while pedestrian detection was evaluated independently on 500 IDD validation images. Thank you — we're ready for your questions."*
