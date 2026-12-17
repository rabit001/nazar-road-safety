def calculate_iou(box_a, box_b):
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])

    intersection = max(0, x2 - x1) * max(0, y2 - y1)

    area_a = max(0, box_a[2] - box_a[0]) * max(
        0, box_a[3] - box_a[1]
    )
    area_b = max(0, box_b[2] - box_b[0]) * max(
        0, box_b[3] - box_b[1]
    )

    union = area_a + area_b - intersection

    return intersection / union if union > 0 else 0.0

def evaluate_detections(
    ground_truth,
    predictions,
    iou_threshold=0.50
):
    class_names = sorted(
        {item["class_name"] for item in ground_truth}
        | {item["class_name"] for item in predictions}
    )

    report = {}
    total_tp = 0
    total_fp = 0
    total_fn = 0

    for class_name in class_names:
        gt_items = [
            item for item in ground_truth
            if item["class_name"] == class_name
        ]

        pred_items = [
            item for item in predictions
            if item["class_name"] == class_name
        ]

        # Highest-IoU matching first, one prediction per GT
        candidates = []

        for pred_index, prediction in enumerate(pred_items):
            for gt_index, gt in enumerate(gt_items):
                iou = calculate_iou(
                    prediction["bbox"],
                    gt["bbox"]
                )

                if iou >= iou_threshold:
                    candidates.append(
                        (iou, pred_index, gt_index)
                    )

        candidates.sort(reverse=True)

        matched_predictions = set()
        matched_ground_truth = set()
        matched_ious = []

        for iou, pred_index, gt_index in candidates:
            if pred_index in matched_predictions:
                continue

            if gt_index in matched_ground_truth:
                continue

            matched_predictions.add(pred_index)
            matched_ground_truth.add(gt_index)
            matched_ious.append(iou)

        tp = len(matched_predictions)
        fp = len(pred_items) - tp
        fn = len(gt_items) - tp

        precision = (
        tp / (tp + fp)
        if tp + fp > 0
        else (0.0 if gt_items else None)
        )

        recall = (
        tp / (tp + fn)
        if tp + fn > 0
        else (0.0 if pred_items else None)
    )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision is not None
            and recall is not None
            and precision + recall > 0
            else (
                0.0
                if precision is not None and recall is not None
                else None
            )
        )

        report[class_name] = {
            "ground_truth": len(gt_items),
            "predictions": len(pred_items),
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "mean_iou": (
                sum(matched_ious) / len(matched_ious)
                if matched_ious else None
            )
        }

        total_tp += tp
        total_fp += fp
        total_fn += fn

    overall_precision = (
        total_tp / (total_tp + total_fp)
        if total_tp + total_fp > 0 else None
    )

    overall_recall = (
        total_tp / (total_tp + total_fn)
        if total_tp + total_fn > 0 else None
    )

    if overall_precision is not None and overall_recall is not None:
        overall_f1 = (
            2 * overall_precision * overall_recall
            / (overall_precision + overall_recall)
            if overall_precision + overall_recall > 0
            else 0.0
        )
    else:
        overall_f1 = None

    return {
        "iou_threshold": iou_threshold,
        "overall": {
            "true_positives": total_tp,
            "false_positives": total_fp,
            "false_negatives": total_fn,
            "precision": overall_precision,
            "recall": overall_recall,
            "f1_score": overall_f1
        },
        "classes": report
    }
