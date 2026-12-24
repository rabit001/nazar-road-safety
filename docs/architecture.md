# NAZAR System Architecture

## 1. Purpose and scope

NAZAR is a software prototype that analyses uploaded traffic videos and presents detected road users, tracked movement, and heuristic risk events for human review. It is a decision-support prototype, not a certified traffic-control system or a validated accident-prediction product.

## 2. High-level flow

```text
Traffic video upload
        |
        v
FastAPI video API and job manager
        |
        v
Frame extraction / video processing
        |
        v
Detector selection (COCO / vehicle / combined)
        |
        v
ByteTrack object association
        |
        v
Movement and trajectory analysis
        |
        v
Conflict / proximity / TTC heuristic analysis
        |
        v
Risk-event lifecycle manager
        |
        +----------------------+
        |                      |
        v                      v
Event repository         Video-job repository
        |                      |
        +----------+-----------+
                   |
                   v
             React dashboard
       (upload, job progress, event review)
```

## 3. Main software boundaries

| Layer | Code location | Responsibility |
|---|---|---|
| HTTP application | `ai-engine/app/main.py` | FastAPI application, lifecycle, CORS, route registration |
| Video API | `ai-engine/app/api/videos.py` | Upload, detector selection, background job endpoints |
| Video job management | `ai-engine/app/api/video_jobs.py` and `video_repository.py` | Job lifecycle and in-memory/MongoDB job persistence |
| Event API | `ai-engine/app/api/events.py` | Query, summarize, retrieve, and update risk events |
| Detection | `ai-engine/app/detection/` | COCO, custom vehicle, and combined detector construction |
| Tracking | `ai-engine/app/tracking/` | ByteTrack association and track history |
| Analytics pipeline | `ai-engine/app/pipeline/traffic_pipeline.py` | Connect detection, tracking, movement, conflict analysis, event management, persistence |
| Risk-event lifecycle | `ai-engine/app/analytics/event_manager.py` | Group observations, update event state, retain evidence references |
| Event persistence | `ai-engine/app/analytics/event_repository.py` | In-memory and MongoDB risk-event repositories |
| MongoDB connection | `ai-engine/app/db/mongo.py` | Environment-based connection and repository setup |
| Web client | `frontend/` | React/Vite dashboard |

## 4. Detector modes

- `coco`: default detector path using the standard COCO model configuration.
- `vehicle`: custom seven-class vehicle checkpoint trained using the full official UVH-26 training split (21,349 images) and evaluated on the official validation split (5,297 images). It does not provide pedestrian detection.
- `combined`: runs the vehicle and IDD-derived pedestrian checkpoints as separate models at inference time. The models are not merged into one set of weights.

The custom modes require the matching checkpoint files and their configured local paths. Checkpoints are not committed to this repository.

## 5. Tracking and risk-event flow

The pipeline sends frame detections to ByteTrack, analyses the resulting track histories for pixel displacement, direction, and pixel velocity, and passes tracks to the conflict-analysis component. Candidate interactions are grouped by track pair by the risk-event manager. Event states are represented as `detected`, `active`, and `resolved`; risk labels include `unknown`, `low`, `medium`, and `high`.

Measurements such as centre distance, bounding-box gap, trajectory intersection, and estimated TTC are image-space or heuristic values. Without camera calibration and field validation, they must not be interpreted as physical distance, road speed, or a confirmed prediction of a collision.

## 6. Persistence and operational behaviour

- When `NAZAR_MONGODB_URI` is unset, the application uses in-memory event and video-job repositories. Data in these repositories is lost when the process stops.
- When a MongoDB URI is configured and the connection succeeds, event records and video-job metadata are stored in MongoDB.
- Stored video-job records contain job metadata and references, not the uploaded video blob itself.
- A backend restart does not automatically resume interrupted processing jobs.
- The dashboard's Camera Locations view contains demonstration data, not live CCTV integrations.

## 7. Interfaces

The backend exposes health, risk-event, and video-job routes. Interactive API documentation is available from FastAPI at `/docs` while the backend is running. The frontend uses `VITE_API_BASE_URL` to locate the backend; its example value is `http://localhost:8000`.

See the root [README](../README.md) for installation commands, environment variables, API route summary, model requirements, and known limitations.
