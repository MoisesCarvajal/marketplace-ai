"""Experimental exposure check calibrated on the ten-source synthetic pilot."""
# Cutoffs frozen on seven pilot sources. The three test sources were not used.
LOW_EXPOSURE = 0.1512310910044323
HIGH_EXPOSURE = 0.4477338164251208


def exposure_features(histogram):
    """Return the dark and bright shares and their signed difference."""
    total = sum(histogram)
    dark = sum(histogram[:11])
    bright = sum(histogram[245:])
    return dark / total, bright / total, (bright - dark) / total


def classify_exposure(histogram):
    _, _, score = exposure_features(histogram)
    if score < LOW_EXPOSURE:
        verdict = "underexposed"
    elif score > HIGH_EXPOSURE:
        verdict = "overexposed"
    else:
        verdict = "no_warning"
    return {"score": score, "verdict": verdict}
