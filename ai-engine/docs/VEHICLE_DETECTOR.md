# NAZAR Vehicle Detector (M9.2)

## Configuration

Set `NAZAR_VEHICLE_MODEL_PATH` in `ai-engine/.env` (or pass `VehicleDetectorConfig(model_path=...)` directly):

```env
NAZAR_VEHICLE_MODEL_PATH=/path/to/best.pt
```

Select the detector explicitly using `create_detector`:

```python
from app.detection import create_detector

# Default COCO detector (unchanged)
coco_detector = create_detector("coco")

# 7-class NAZAR vehicle detector
vehicle_detector = create_detector("vehicle")
```

## Supported Classes

The 5K-trained checkpoint detects 7 vehicle classes only:
- `0`: `car`
- `1`: `bus`
- `2`: `truck`
- `3`: `three_wheeler`
- `4`: `two_wheeler`
- `5`: `bicycle`
- `6`: `other_vehicle`

> **Important:** This checkpoint is **vehicle-only**. Pedestrian detection is not supplied by this model, and `two_wheeler` is never mapped to pedestrian detection.

## Ultralytics Licensing Considerations

`ultralytics` is distributed under **AGPL-3.0** (with commercial enterprise licensing available from Ultralytics). If NAZAR is deployed as a network service or commercial product, review AGPL-3.0 compliance or obtain an Ultralytics commercial license before production distribution.
