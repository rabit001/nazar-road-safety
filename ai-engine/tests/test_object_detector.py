from app.detection.object_detector import TARGET_CLASSES

def test_target_classes():
    assert TARGET_CLASSES[0] == "person"
    assert TARGET_CLASSES[1] == "bicycle"
    assert TARGET_CLASSES[2] == "car"
    assert TARGET_CLASSES[3] == "motorcycle"
    assert TARGET_CLASSES[5] == "bus"

def test_target_classes_are_unique():
    assert len(TARGET_CLASSES) == len(set(TARGET_CLASSES.values()))
