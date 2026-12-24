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

The P26 verification run recorded **106 passed and 2 warnings** using `pytest tests -q` (7.89 seconds). This is a recorded run on the project checkout at that time, not a claim that CI or a fresh clean-machine run has passed at every later documentation commit. The covered areas include tracking, movement analysis, risk/event management, repositories, pipeline behaviour, video API validation, and mocked/API integration tests. Re-run the command above on the exact checkout being evaluated to obtain a fresh result.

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

### P26 engineering verification snapshot

| Check | Recorded result |
|---|---|
| Backend CPU test suite (`pytest tests -q`) | 106 passed; 2 warnings; 7.89 seconds |
| Frontend production build (`npm run build`) | Passed; 2,075 modules transformed; 2.61 seconds |
| Git synchronization at P26 | `main` and `origin/main` matched at `910fe52000acd9acf32b3a56f010369964473fdb` before subsequent README/technical-documentation-only commits |
| Existing P23 release candidate ZIP | 30.09 MB; 1,995 files; 0 forbidden files; SHA-256 `9DE6D59539E0BEA4E2A6A44A2E4D04BF80C929BFEBACAA9B241AF29A5C3E411C` |

These are recorded engineering verification results, not evidence of reduced crashes, calibrated real-world speeds/distances, or validated accident prediction. The P23 ZIP predates the later documentation updates and must be regenerated and re-verified before final distribution.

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
