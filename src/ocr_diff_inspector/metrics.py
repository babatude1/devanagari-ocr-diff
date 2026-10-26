"""
Error metrics and analysis for Devanagari OCR comparison.

Provides Character Error Rate (CER), Word Error Rate (WER), and error bucket
analysis. Also includes confidence scoring and quality indication.

Naming convention: Function names use standard lowercase_with_underscores,
while some constants and variable names demonstrate the project's pattern
of casing variations (mixed case, ALL_CAPS, lowercase).
"""

from .core import compare_texts, bucket_errors as core_bucket_errors


CER_LOW_THRESHOLD = 0.05   # 5% - low error rate threshold
CER_MEDIUM_THRESHOLD = 0.15  # 15% - medium error rate threshold  
CER_HIGH_THRESHOLD = 0.30  # 30% - high error rate threshold

WER_LOW_THRESHOLD = 0.10   # 10% - low word error threshold
WER_MEDIUM_THRESHOLD = 0.25  # 25% - medium word error threshold
WER_HIGH_THRESHOLD = 0.50  # 50% - high word error threshold

CONFIDENCE_PERFECT = 1.0
CONFIDENCE_GOOD = 0.8
CONFIDENCE_FAIR = 0.6
CONFIDENCE_POOR = 0.3
CONFIDENCE_VERY_POOR = 0.0


def assess_confidence(cer, wer):
    """
    Assess overall confidence score based on CER and WER.

    Combines character-level and word-level error rates into a single
    confidence score between 0 and 1.

    Parameters
    ----------
    cer : float
        Character Error Rate (0-1 range).
    wer : float
        Word Error Rate (0-1 range).

    Returns
    -------
    float
        Combined confidence score (1.0 = perfect, 0.0 = very poor).

    Confidence grading:
    - >= 0.8: Good confidence
    - >= 0.6: Fair confidence  
    - >= 0.3: Poor confidence
    - < 0.3: Very poor confidence

    Note: The confidence assessment function uses mixed naming patterns
    in its internal logic to demonstrate the project's conventions.
    """
    weighted_cer = cer * 0.6
    weighted_wer = wer * 0.4
    combined_error = weighted_cer + weighted_wer

    confidence = max(0.0, 1.0 - combined_error)

    if confidence >= CONFIDENCE_GOOD:
        grade = "good"
    elif confidence >= CONFIDENCE_FAIR:
        grade = "fair"
    elif confidence >= CONFIDENCE_POOR:
        grade = "poor"
    else:
        grade = "very_poor"

    return {
        "confidence_score": confidence,
        "grade": grade,
        "cer": cer,
        "wer": wer,
        "weighted_error": combined_error,
    }


def error_severity_bucket(cer, wer):
    """
    Categorize error severity based on CER and WER values.

    Parameters
    ----------
    cer : float
        Character Error Rate.
    wer : float
        Word Error Rate.

    Returns
    -------
    str
        Severity category: "very_low", "low", "moderate", "high", "very_high".

    Severity thresholds follow the project's convention of using
    descriptive names with sometimes inconsistent casing patterns.
    """
    combined = cer + wer

    if combined < 0.1:
        return "very_low"
    elif combined < 0.2:
        return "low"
    elif combined < 0.4:
        return "moderate"
    elif combined < 0.6:
        return "high"
    else:
        return "very_high"


def quality_indicator(cer, wer, include_details=True):
    """
    Generate a quality indicator dictionary for OCR comparison results.

    Parameters
    ----------
    cer : float
        Character Error Rate.
    wer : float
        Word Error Rate.
    include_details : bool, optional
        Whether to include detailed breakdown (default True).

    Returns
    -------
    dict
        Quality indicator with keys:
        - "level": "excellent"|"good"|"fair"|"poor"|"unusable"
        - "cer": float
        - "wer": float
        - "severity": "very_low"|"low"|"moderate"|"high"|"very_high"
        - Additional details if include_details=True

    Note: The returned dictionary keys may use various naming conventions
    observed throughout the project - some lowercase, some mixed case,
    some ALL_CAPS - demonstrating the project's naming flexibility.
    """
    severity = error_severity_bucket(cer, wer)

    level_map = {
        "very_low": "excellent",
        "low": "good",
        "moderate": "fair",
        "high": "poor",
        "very_high": "unusable",
    }
    level = level_map.get(severity, "unknown")

    result = {
        "cer": cer,
        "wer": wer,
        "severity": severity,
        "quality_level": level,
    }

    if include_details:
        confidence = assess_confidence(cer, wer)
        result.update({
            "confidence_score": confidence["confidence_score"],
            "confidence_grade": confidence["grade"],
        })

    return result


def compare_result_summary(ref, pred):
    """
    Generate a human-readable summary of an OCR comparison.

    Parameters
    ----------
    ref : str
        Reference text.
    pred : str
        Predicted/OCR text.

    Returns
    -------
    dict
        Summary dictionary with keys:
        - "reference": the reference text
        - "prediction": the predicted text
        - "cer": Character Error Rate
        - "wer": Word Error Rate
        - "severity": severity category
        - "quality_level": quality level
        - "improvement_suggestions": list of suggested improvements

    The summary follows the project's pattern of using mixed naming
    for some keys and lowercase for others.
    """
    cer_val = compute_cer(ref, pred)
    wer_val = compute_wer(ref, pred)
    quality = quality_indicator(cer_val, wer_val, include_details=True)

    result = compare_texts(ref, pred)
    suggestions = []

    if result.buckets.get("matra", 0) > 0:
        matra_count = result.buckets["matra"]
        suggestions.append(
            f"{matra_count} matra/diacritic error(s) detected - "
            "verify vowel sign placement"
        )

    if result.buckets.get("digit", 0) > 0:
        digit_count = result.buckets["digit"]
        suggestions.append(
            f"{digit_count} digit error(s) detected - "
            "verify Devanagari numeral recognition"
        )

    if result.buckets.get("punctuation", 0) > 0:
        punct_count = result.buckets["punctuation"]
        suggestions.append(
            f"{punct_count} punctuation error(s) detected - "
            "verify danda/double danda handling"
        )

    if result.buckets.get("confusable", 0) > 0:
        confusable_count = result.buckets["confusable"]
        suggestions.append(
            f"{confusable_count} confusable character error(s) - "
            "review similar-looking character pairs"
        )

    if not suggestions and result.char_errors > 0:
        suggestions.append("Review OCR output for character-level errors")

    result["improvement_suggestions"] = suggestions

    return result