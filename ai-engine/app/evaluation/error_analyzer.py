def analyze_detection_errors(
    ground_truth,
    predictions,
    iou_threshold=0.50
):
    """
    Diagnose detection errors using class-independent IoU matching.

    Each ground-truth object and prediction can participate in
    at most one diagnostic match.

    Categories:
    - correct_class_match
    - classification_mismatch
    - missed_ground_truth
    - unmatched_prediction
    """

    from app.evaluation.evaluator import calculate_iou
    candidates = []

    for gt_index, gt in enumerate(ground_truth):
        for pred_index, prediction in enumerate(predictions):
            iou = calculate_iou(
                gt["bbox"],
                prediction["bbox"]
            )

            if iou >= iou_threshold:
                candidates.append(
                    (iou, gt_index, pred_index)
                )

    # Highest-IoU pairs are considered first
    candidates.sort(reverse=True)

    matched_gt = set()
    matched_predictions = set()

    correct_matches = []
    classification_mismatches = []

    for iou, gt_index, pred_index in candidates:
        if gt_index in matched_gt:
            continue

        if pred_index in matched_predictions:
            continue

        gt = ground_truth[gt_index]
        prediction = predictions[pred_index]

        matched_gt.add(gt_index)
        matched_predictions.add(pred_index)

        match_details = {
            "ground_truth_index": gt_index,
            "prediction_index": pred_index,
            "ground_truth_class": gt["class_name"],
            "predicted_class": prediction["class_name"],
            "confidence": prediction.get("confidence"),
            "iou": round(iou, 4),
            "ground_truth_bbox": gt["bbox"],
            "prediction_bbox": prediction["bbox"]
        }

        if gt["class_name"] == prediction["class_name"]:
            correct_matches.append(match_details)
        else:
            classification_mismatches.append(match_details)

    
    missed_ground_truth = []

    for gt_index, gt in enumerate(ground_truth):
        if gt_index not in matched_gt:
            best_iou = 0.0
            best_prediction = None
            best_prediction_index = None

            for pred_index, prediction in enumerate(predictions):
                iou = calculate_iou(
                    gt["bbox"],
                    prediction["bbox"]
                )

                if iou > best_iou:
                    best_iou = iou
                    best_prediction = prediction
                    best_prediction_index = pred_index

            missed_ground_truth.append({
                "ground_truth_index": gt_index,
                "ground_truth_class": gt["class_name"],
                "ground_truth_bbox": gt["bbox"],
                "best_overlap_class": (
                    best_prediction["class_name"]
                    if best_prediction else None
                ),
                "best_overlap_iou": round(best_iou, 4),
                "best_overlap_prediction_bbox": (
                    best_prediction["bbox"]
                    if best_prediction else None
                ),
                "best_overlap_prediction_index": (
                    best_prediction_index
                ),
                "best_overlap_confidence": (
                    best_prediction.get("confidence")
                    if best_prediction else None
                ),
                "reason": (
                    "overlap_below_threshold"
                    if best_prediction
                    else "no_prediction"
                )
            })


    unmatched_predictions = []

    for pred_index, prediction in enumerate(predictions):
        if pred_index not in matched_predictions:
            best_iou = 0.0
            best_ground_truth = None

            for gt in ground_truth:
                iou = calculate_iou(
                    prediction["bbox"],
                    gt["bbox"]
                )

                if iou > best_iou:
                    best_iou = iou
                    best_ground_truth = gt

            unmatched_predictions.append({
                "prediction_index": pred_index,
                "predicted_class": prediction["class_name"],
                "confidence": prediction.get("confidence"),
                "prediction_bbox": prediction["bbox"],
                "best_overlap_class": (
                    best_ground_truth["class_name"]
                    if best_ground_truth else None
                ),
                "best_overlap_iou": round(best_iou, 4),
                "reason": (
                    "overlap_below_threshold"
                    if best_ground_truth
                    else "no_ground_truth"
                )
            })

    return {
        "iou_threshold": iou_threshold,
        "summary": {
            "correct_class_matches": len(correct_matches),
            "classification_mismatches": len(
                classification_mismatches
            ),
            "missed_ground_truth": len(missed_ground_truth),
            "unmatched_predictions": len(unmatched_predictions)
        },
        "correct_matches": correct_matches,
        "classification_mismatches": classification_mismatches,
        "missed_ground_truth": missed_ground_truth,
        "unmatched_predictions": unmatched_predictions
    }
