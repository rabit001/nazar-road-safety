# NAZAR Testing and Validation

## 1. Purpose

This document describes the available local verification commands and the validation evidence currently recorded for the prototype. Test totals below are historical project results from documented development runs; they are not a claim that CI or a fresh clean-machine run has passed at the current commit.

## 2. Environment

Use the runtime versions and installation steps in the root [README](../README.md). Backend tests are run from `ai-engine`; frontend build verification is run from `frontend`.

## 3. Backend tests

From the repository root in PowerShell:

```powershell
cd ai-engine
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m pytest -q
```

Or, after the virtual environment exists:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The documented complete backend CPU test run recorded **86 passed**. The covered areas include tracking, movement analysis, risk/event management, repositories, pipeline behaviour, video API validation, and mocked/API integration tests. Re-run the command above on the exact checkout being evaluated to obtain a fresh result.

## 4. Frontend build

From the repository root:

```powershell
cd frontend
npm ci
npm run build
```

The lockfile is committed so npm can install the locked dependency graph. A successful production build verifies compilation/bundling; it does not by itself prove that every dashboard workflow works against a live backend.

## 5. Local API smoke test

Start the backend from `ai-engine`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Then check:

- `GET http://127.0.0.1:8000/` for service metadata.
- `GET http://127.0.0.1:8000/api/health` for API/database health.
- `http://127.0.0.1:8000/docs` for the interactive OpenAPI page.

For a video smoke test, use a short traffic clip that you are legally permitted to process. Start with the default `coco` detector. The custom `vehicle` and `combined` modes require the matching checkpoint files and configured paths. Follow job status and retrieve results using the video-job endpoints documented in the root README.

## 6. Recorded prototype validation evidence

The root README records these development runs:

| Run | Recorded observation | Interpretation |
|---|---|---|
| Backend CPU suite | 86 passed | Historical unit/API test result; rerun locally for current verification |
| M10.8 real-video run | 420 source frames; 4,312 tracked vehicle detections; 34 track IDs; 705 risk events | Vehicle-focused clip; zero pedestrian detections in this clip does not validate pedestrian performance |
| M10.9A IDD image-level run | 500 images; 860 ground-truth pedestrians; 190 predicted pedestrians; 1,363 predicted vehicles; 44.4 ms/image on GPU | Image-level pilot evaluation, not continuous-video validation |
| M11.1 browser upload | 202 Accepted; 300 of 420 frames processed; job completed | Demonstrates configured upload cap behaviour in that run |

These figures describe engineering tests and prototype observations. They are not evidence of reduced crashes, calibrated real-world speeds/distances, or validated accident prediction.

## 7. Known gaps and failure conditions

- Continuous validation on pedestrian-containing traffic videos remains necessary.
- Small and distant pedestrians can be missed by the pilot pedestrian model.
- Pixel-space movement and risk measurements are not calibrated to physical road units.
- TTC and risk categories are heuristic indicators, not validated collision forecasts.
- Camera Locations in the dashboard is demonstration data, not a live camera integration.
- The default processing configuration limits the number of frames handled per upload; the cited browser run processed 300 of 420 frames.
- Interrupted video jobs are not automatically resumed after a backend restart.
- A failed-job retry was covered by backend API tests but was not triggered in the cited live browser run.
- A clean installation and full end-to-end run should be repeated on the evaluator's target machine with permitted sample footage and the required model checkpoints.

## 8. Reporting a new test run

When recording a new result, include:

1. Commit SHA and operating system.
2. Python and Node.js versions.
3. Exact command executed.
4. Test count and pass/fail/skip totals.
5. Whether MongoDB or the in-memory fallback was used.
6. Detector mode and checkpoint identity, without publishing private weights.
7. Input video/image source, permission status, frame/image count, and processing limits.
8. Failure cases and limitations observed.

Do not overwrite historical test figures with a new total unless the new run is complete and its environment and command are recorded.
