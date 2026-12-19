# NAZAR — Hackathon Judge Q&A (25+ Questions)

### 1. Problem & Motivation
**Q1. What problem does NAZAR solve?**
Unstructured Indian road traffic—especially around bus stops—mixes buses, two-wheelers, three-wheelers, and pedestrians. NAZAR detects and tracks these participants to surface potential near-miss interactions.

**Q2. Why not use a standard pretrained COCO model?**
Pretrained YOLOv8s COCO achieved only `0.3023` mAP50 on our 500-image Indian traffic test set (`uvh26_test`) and completely missed Indian classes like `three_wheeler` (`0.000` AP50). Our 5K fine-tuned vehicle model reached `0.7508` mAP50 (+44.85%).

### 2. AI Detection & Datasets
**Q3. What classes does NAZAR detect?**
In `CombinedDetector`, 8 canonical classes: `0: car`, `1: bus`, `2: truck`, `3: three_wheeler`, `4: two_wheeler`, `5: bicycle`, `6: other_vehicle`, and `7: pedestrian`.

**Q4. Why did you train two separate YOLO models instead of one?**
UVH-26 provides strong Indian vehicle annotations without pedestrians, while IDD Detection explicitly separates `person` (pedestrian) from `rider`. Keeping them separate avoids merging `two_wheeler` with pedestrians and lets us tune confidence independently (`0.25` vehicle, `0.15` pedestrian).

**Q5. How do you prevent class ID collisions in `CombinedDetector`?**
`VehicleDetector` outputs `0–6` and the pedestrian model's class `0` is explicitly remapped to `7: pedestrian` (`PEDESTRIAN_CLASS_ID = 7`).

**Q6. What are your exact 5K vehicle model metrics?**
On the 500-image `uvh26_test` set (`imgsz=1280`, `conf=0.25`, `iou=0.45`): Precision `0.8014`, Recall `0.7509`, F1 `0.7753`, mAP50 `0.7508`, mAP50-95 `0.6372` (`16.6 ms` inference on RTX A2000).

**Q7. What are your pedestrian model metrics and why is recall `0.3977`?**
On 500 IDD `val` images (`860` pedestrians) at `conf=0.15`, `imgsz=640`: Precision `0.6719`, Recall `0.3977`, F1 `0.4996`, mAP50 `0.3637`. Recall is limited because `imgsz=640` downscales `1920x1080` frames 3x and the pilot used 2,000 images for 30 epochs.

**Q8. Did you validate pedestrian detection on continuous video?**
No. `video95.MOV` is vehicle-only (`0` pedestrians). Pedestrian + vehicle combined inference was validated on 500 independent IDD `val` images (`M10.9A`: `860` GT, `190` predicted pedestrians, `1,363` vehicles).

### 3. Tracking & Movement Analysis
**Q9. Which tracker do you use and why?**
Ultralytics `BYTETracker`, because it associates both high- and low-confidence detections across frames without requiring a separate ReID network.

**Q10. How do you handle temporarily occluded or missed detections?**
`TrackHistoryManager` marks unseen tracks as `lost` and retains them up to `max_missed_frames` (default `30`) before expiring them.

**Q11. How do you calculate velocity?**
`MovementAnalyzer` computes image-space pixel velocity (`velocity_px_per_sec`) from consecutive centers only when timestamps are finite and strictly increasing (`curr_ts > prev_ts`).

**Q12. Does NAZAR report real-world speed in km/h?**
No. Without camera homography/calibration, all distances and velocities are strictly in image-space pixels.

### 4. Risk Analytics & TTC
**Q13. How does NAZAR avoid false near-miss alerts for parked vehicles?**
`ConflictAnalyzer` never classifies simple proximity alone as `medium` or `high` risk; stationary or parallel objects within proximity are capped at `low`.

**Q14. How is Time-to-Collision (TTC) computed?**
`TTCEstimator` projects relative velocity onto the relative position vector (`closing_speed = -dot(r, v_rel) / ||r||`). If objects are moving apart, parallel, or lack valid history/timestamps, TTC returns `available=False` with an explicit reason.

**Q15. How do you prevent duplicate alerts across consecutive frames?**
`ConflictAnalyzer` enforces per-pair cooldown (`cooldown_frames`), and `RiskEventManager` groups consecutive observations of the same unordered track pair into one `ManagedRiskEvent` (`detected` → `active` → `resolved`).

**Q16. Is this a validated accident-prediction system?**
No. It is explicitly documented as a prototype image-space risk estimator.

### 5. Backend, Database & Frontend
**Q17. How is MongoDB used?**
`MongoRiskEventRepository` and `MongoVideoJobRepository` store structured event/job metadata and lightweight frame/video references in MongoDB Atlas—never raw video blobs.

**Q18. What happens if MongoDB is unreachable?**
`DatabaseUnavailableError` is caught cleanly: `/api/health` reports `database: "unavailable"`, event endpoints return `503 Service Unavailable`, and `InMemoryRiskEventRepository` is available for isolated CPU tests.

**Q19. How does the frontend handle large video uploads?**
`POST /api/videos/upload` validates extension (`.mp4`, `.avi`, `.mov`, `.mkv`), size (`<= 100 MB`), and readability, then processes frames in FastAPI `BackgroundTasks` while the UI polls `GET /api/videos/jobs/{job_id}`.

**Q20. Are Camera Locations live?**
No, `Camera Locations` is explicitly labelled as `(Demo Data)` in the UI.

### 6. Testing, Privacy, Licensing & Future Work
**Q21. How is the system tested?**
`86` CPU backend unit/integration tests pass using mocked detectors/DBs, plus `npm run build` for the React frontend and live browser/MongoDB verification.

**Q22. How does NAZAR handle privacy?**
No face recognition or license-plate OCR is performed, and uploaded videos are not stored in MongoDB.

**Q23. What are the licensing considerations?**
`ultralytics` is AGPL-3.0 (commercial license needed for proprietary/networked commercial use), and IDD Detection is academic/non-commercial EULA.

**Q24. What is the inference performance?**
On RTX A2000 12GB, `CombinedDetector` averaged `56.80 ms` per `1920x1080` image after warmup (`44.4 ms` in `M10.9A`).

**Q25. What are the next steps after the hackathon?**
1) Acquire licensed pedestrian-containing Indian traffic video for continuous tracking validation, 2) train the pedestrian model at `imgsz=960/1280` on the full IDD split, and 3) add camera homography calibration for real-world meter/km/h metrics.
