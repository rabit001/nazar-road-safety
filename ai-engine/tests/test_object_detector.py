from app.detection.object_detector import TARGET_CLASSES

def test_target_classes():
    assert TARGET_CLASSES[0] == "person"
    assert TARGET_CLASSES[1] == "bicycle"
    assert TARGET_CLASSES[2] == "car"
    assert TARGET_CLASSES[3] == "motorcycle"
    assert TARGET_CLASSES[5] == "bus"
    assert TARGET_CLASSES[7] == "truck"

def test_target_classes_are_unique():
    assert len(TARGET_CLASSES) == len(set(TARGET_CLASSES.values()))

def test_target_class_ids_match_coco():
    assert set(TARGET_CLASSES.keys()) == {0, 1, 2, 3, 5, 7}
