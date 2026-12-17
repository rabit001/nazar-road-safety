from app.evaluation.error_analyzer import analyze_detection_errors

def test_correct_class_match():
    gt = [{"class_name": "person", "bbox": [10, 10, 100, 100]}]
    pred = [{
        "class_name": "person",
        "bbox": [10, 10, 100, 100],
        "confidence": 0.9
    }]

    result = analyze_detection_errors(gt, pred)

    assert result["summary"]["correct_class_matches"] == 1
    assert result["summary"]["classification_mismatches"] == 0
    assert result["summary"]["missed_ground_truth"] == 0
    assert result["summary"]["unmatched_predictions"] == 0

def test_classification_mismatch():
    gt = [{"class_name": "auto_rickshaw", "bbox": [10, 10, 100, 100]}]
    pred = [{
        "class_name": "car",
        "bbox": [10, 10, 100, 100],
        "confidence": 0.85
    }]

    result = analyze_detection_errors(gt, pred)

    assert result["summary"]["classification_mismatches"] == 1
    assert result["classification_mismatches"][0]["iou"] == 1.0

def test_missed_ground_truth():
    gt = [{"class_name": "motorcycle", "bbox": [10, 10, 100, 100]}]

    result = analyze_detection_errors(gt, [])

    assert result["summary"]["missed_ground_truth"] == 1

def test_unmatched_prediction():
    pred = [{
        "class_name": "person",
        "bbox": [200, 200, 300, 300],
        "confidence": 0.8
    }]

    result = analyze_detection_errors([], pred)

    assert result["summary"]["unmatched_predictions"] == 1

def test_low_iou_does_not_match():
    gt = [{"class_name": "car", "bbox": [0, 0, 100, 100]}]
    pred = [{
        "class_name": "car",
        "bbox": [150, 150, 250, 250],
        "confidence": 0.9
    }]

    result = analyze_detection_errors(gt, pred)

    assert result["summary"]["correct_class_matches"] == 0
    assert result["summary"]["missed_ground_truth"] == 1
    assert result["summary"]["unmatched_predictions"] == 1

def test_one_prediction_cannot_match_multiple_objects():
    gt = [
        {"class_name": "person", "bbox": [10, 10, 100, 100]},
        {"class_name": "person", "bbox": [20, 20, 110, 110]}
    ]

    pred = [{
        "class_name": "person",
        "bbox": [10, 10, 100, 100],
        "confidence": 0.95
    }]

    result = analyze_detection_errors(gt, pred)

    assert result["summary"]["correct_class_matches"] == 1
    assert result["summary"]["missed_ground_truth"] == 1
