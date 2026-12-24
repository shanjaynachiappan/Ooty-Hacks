"""Quality-aware decision layer over a closed-set prediction. EXPLORATORY: thresholds are not calibrated.

"Potentially unfamiliar" means "unlike the training data for the 20 known species". It is not evidence of a new species.
"""
CATEGORIES = ("Known candidate", "Potentially unfamiliar", "Ambiguous", "Invalid or poor-quality observation")


def decide(prediction, novelty_score, thresholds):
    """prediction: dict from ImageClassifier/AudioClassifier. Quality is checked first, so a poor input never raises an unfamiliar alert."""
    if prediction["status"] != "ok":
        return dict(category=CATEGORIES[3], reason="input could not be used: " + str(prediction.get("error")))
    if prediction["quality_warnings"]:
        return dict(category=CATEGORIES[3], reason="quality flags: " + ", ".join(prediction["quality_warnings"]))
    if novelty_score is None:
        return dict(category=CATEGORIES[2], reason="no novelty score available")
    if novelty_score > thresholds["unfamiliar"]:
        return dict(category=CATEGORIES[1], reason="score above the 95th percentile of known validation samples")
    margin = prediction["top5"][0]["confidence"] - prediction["top5"][1]["confidence"]
    if novelty_score > thresholds["ambiguous"]:
        return dict(category=CATEGORIES[2], reason="score between the 80th and 95th percentiles of known validation samples")
    if margin < thresholds["min_margin"]:
        return dict(category=CATEGORIES[2], reason="top two species are close")
    return dict(category=CATEGORIES[0], reason="within the range of known validation samples")
