import cv2
import json
from pathlib import Path

IMAGE_PATH = Path("data/test/traffic.jpg")
OUTPUT_PATH = Path("annotations/traffic.json")
BACKUP_PATH = Path("annotations/traffic.json.bak")

# NAZAR custom class IDs
CLASSES = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
    8: "auto_rickshaw",
    9: "e_rickshaw",
    10: "cycle_rickshaw",
    11: "tractor",
    12: "animal",
    13: "traffic_light",
    14: "other_vehicle",
}

# Keyboard shortcuts for selecting classes
KEY_TO_CLASS = {
    ord("0"): 0,
    ord("1"): 1,
    ord("2"): 2,
    ord("3"): 3,
    ord("5"): 5,
    ord("7"): 7,
    ord("8"): 8,
    ord("9"): 9,
    ord("a"): 10,
    ord("b"): 11,
    ord("c"): 12,
    ord("d"): 13,
    ord("e"): 14,
}

image = cv2.imread(str(IMAGE_PATH))

if image is None:
    raise FileNotFoundError(f"Cannot read image: {IMAGE_PATH}")

height, width = image.shape[:2]

scale = min(1400 / width, 850 / height, 1.0)
display_width = int(width * scale)
display_height = int(height * scale)

# Load existing annotations
annotations = []

if OUTPUT_PATH.exists():
    existing_data = json.loads(
        OUTPUT_PATH.read_text(encoding="utf-8")
    )

    annotations = existing_data.get("annotations", [])

    print(f"\nLoaded {len(annotations)} existing annotations.")

    # Check whether existing labels use supported classes
    for item in annotations:
        if item.get("class_id") not in CLASSES:
            raise ValueError(
                f"Unsupported existing class ID: {item.get('class_id')}"
            )

        if item.get("class_name") != CLASSES[item["class_id"]]:
            raise ValueError(
                f"Class mismatch in existing annotation: {item}"
            )

drawing = False
start_point = None
end_point = None
selected_class = 0


def mouse_callback(event, x, y, flags, param):
    global drawing, start_point, end_point

    if event == cv2.EVENT_LBUTTONDOWN:
        drawing = True
        start_point = (x, y)
        end_point = (x, y)

    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        end_point = (x, y)

    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False
        end_point = (x, y)

        x1 = min(start_point[0], end_point[0])
        y1 = min(start_point[1], end_point[1])
        x2 = max(start_point[0], end_point[0])
        y2 = max(start_point[1], end_point[1])

        if x2 - x1 < 3 or y2 - y1 < 3:
            return

        # Convert display coordinates to original image coordinates
        original_bbox = [
            round(x1 / scale, 2),
            round(y1 / scale, 2),
            round(x2 / scale, 2),
            round(y2 / scale, 2),
        ]

        annotations.append({
            "class_id": selected_class,
            "class_name": CLASSES[selected_class],
            "bbox": original_bbox
        })

        print(
            f"Added {CLASSES[selected_class]} | "
            f"Total: {len(annotations)}"
        )


def save_annotations():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Create a backup before replacing an existing annotation file
    if OUTPUT_PATH.exists():
        BACKUP_PATH.write_bytes(OUTPUT_PATH.read_bytes())
        print(f"Backup created: {BACKUP_PATH}")

    data = {
        "image": IMAGE_PATH.as_posix(),
        "width": width,
        "height": height,
        "annotations": annotations
    }

    OUTPUT_PATH.write_text(
        json.dumps(data, indent=4),
        encoding="utf-8"
    )

    print(
        f"Saved {len(annotations)} annotations "
        f"to {OUTPUT_PATH}"
    )


def print_class_counts():
    print("\nCurrent annotation counts:")

    for class_id, class_name in CLASSES.items():
        count = sum(
            item["class_id"] == class_id
            for item in annotations
        )
        print(f"{class_name}: {count}")

    print(f"Total: {len(annotations)}")


window = "NAZAR Ground Truth Annotator"

cv2.namedWindow(window)
cv2.setMouseCallback(window, mouse_callback)

print("\n========== NAZAR ANNOTATION TOOL ==========")
print("0 = Person")
print("1 = Bicycle")
print("2 = Car")
print("3 = Motorcycle")
print("5 = Bus")
print("7 = Truck")
print("8 = Auto-rickshaw")
print("9 = E-rickshaw")
print("A = Cycle-rickshaw")
print("B = Tractor")
print("C = Animal")
print("D = Traffic light")
print("E = Other Vehicle")
print("-------------------------------------------")
print("U = Undo last annotation")
print("S = Save annotations")
print("Q = Save and quit")
print("===========================================\n")

print_class_counts()

while True:
    display = cv2.resize(
        image,
        (display_width, display_height)
    )

    # Draw existing annotations
    for item in annotations:
        x1, y1, x2, y2 = item["bbox"]

        x1, y1, x2, y2 = [
            int(value * scale)
            for value in (x1, y1, x2, y2)
        ]

        cv2.rectangle(
            display,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

        label = item["class_name"]

        cv2.putText(
            display,
            label,
            (x1, max(y1 - 5, 15)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 0),
            1
        )

    # Draw the box currently being created
    if drawing and start_point and end_point:
        cv2.rectangle(
            display,
            start_point,
            end_point,
            (0, 255, 255),
            2
        )

    status = (
        f"Class: {CLASSES[selected_class]} | "
        f"Annotations: {len(annotations)}"
    )

    cv2.putText(
        display,
        status,
        (15, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 0, 255),
        2
    )

    cv2.imshow(window, display)

    key = cv2.waitKey(20) & 0xFF

    # Select class
    if key in KEY_TO_CLASS:
        selected_class = KEY_TO_CLASS[key]
        print(f"Selected: {CLASSES[selected_class]}")

    # Undo last annotation
    elif key == ord("u"):
        if annotations:
            removed = annotations.pop()
            print(f"Removed: {removed['class_name']}")
        else:
            print("No annotations to undo.")

    # Save
    elif key == ord("s"):
        save_annotations()
        print_class_counts()

    # Save and exit
    elif key == ord("q"):
        save_annotations()
        print_class_counts()
        break

cv2.destroyAllWindows()
