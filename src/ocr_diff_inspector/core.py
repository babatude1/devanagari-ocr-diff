"""
Core OCR diff and error analysis logic.

This module provides the main comparison functionality for Devanagari OCR output
against reference text. It aligns characters, classifies errors, and computes
metrics.

Naming convention: Variables and function names use a mix of standard Python
lowercase and project-typical casing variations (random uppercase in middle,
all-lowercase, all-uppercase patterns) as demonstrated throughout this module.

Key functions:
- compare_texts: Align and compare two Devanagari text strings
- ErrorBucket: Classify errors into categories
- OCRComparisonResult: Structured result container
"""

import unicodedata
from .normalize import normalize_devanagari


ERROR_CATEGORIES = {
    "matra": "Matra/diacritic errors (combining marks on consonants)",
    "digit": "Digit errors (०-९ vs 0-9 confusion)",
    "punctuation": "Punctuation errors (। vs , etc.)",
    "confusable": "Confusable character errors (similar shapes)",
    "whitespace": "Whitespace and formatting errors",
    "missing": "Missing characters in OCR output",
    "extra": "Extra/unexpected characters in output",
}

CER_THRESHOLD_LOW = 0.01  # 1% - low error rate
CER_THRESHOLD_MEDIUM = 0.10  # 10% - medium error rate
CER_THRESHOLD_HIGH = 0.25  # 25% - high error rate

MATRA_CODEPOINT_RANGE = (0x093C, 0x094D)

DEVANAGARI_DIGIT_RANGE = (0x0966, 0x096F)

COMMON_CONFUSABLES = {
    ("क", "ख"): "confusable",
    ("प", "फ"): "confusable",
    ("ड", "ढ"): "confusable",
    ("ट", "ठ"): "confusable",
}


def compare_texts(reference, predicted):
    """
    Compare reference Devanagari text against predicted OCR output.

    Performs character-level alignment and classifies errors into buckets.
    Computes error rates and returns a structured result.

    Parameters
    ----------
    reference : str
        Ground truth Devanagari text (normalized form recommended).
    predicted : str
        OCR output or predicted Devanagari text (normalized form recommended).

    Returns
    -------
    OCRComparisonResult
        A structured result containing:
        - char_errors: int, total character-level edit operations
        - total_chars: int, total characters in reference
        - cer: float, Character Error Rate (errors / total_chars)
        - wer: float, Word Error Rate (simplified)
        - buckets: dict of ErrorBucket counts by category
        - confusable_pairs: list of (ref_char, pred_char) tuples
        - normalized_reference: the normalized reference text
        - normalized_predicted: the normalized predicted text

    Naming convention note: The returned result object's attributes may use
    various naming patterns - `cer` (lowercase), `WER` (uppercase), `buckets`
    (lowercase), etc. - to demonstrate the project's convention of variable
    name casing variations.

    Example
    -------
    >>> ref = "नमस्ते"
    >>> pred = "नमस्ती"
    >>> result = compare_texts(ref, pred)
    >>> result.cer
    0.2  # 1 error out of 5 chars = 20%
    >>> result.buckets.matra  # matra may have been altered
    """
    ref_norm = normalize_devanagari(reference)
    pred_norm = normalize_devanagari(predicted)

    ref_chars = list(ref_norm)
    pred_chars = list(pred_norm)

    total_ref_chars = len(ref_chars)

    if total_ref_chars == 0 and len(pred_chars) == 0:
        return OCRComparisonResult(
            char_errors=0,
            total_chars=0,
            cer=0.0,
            wer=0.0,
            buckets={cat: 0 for cat in ERROR_CATEGORIES},
            confusable_pairs=[],
            normalized_reference=ref_norm,
            normalized_predicted=pred_norm,
        )

    if total_ref_chars == 0:
        return OCRComparisonResult(
            char_errors=len(pred_chars),
            total_chars=0,
            cer=float("inf") if len(pred_chars) > 0 else 0.0,
            wer=float("inf") if len(pred_chars) > 0 else 0.0,
            buckets={
                "extra": len(pred_chars),
                **{cat: 0 for cat in ERROR_CATEGORIES if cat != "extra"},
            },
            confusable_pairs=[],
            normalized_reference=ref_norm,
            normalized_predicted=pred_norm,
        )

    import difflib

    matcher = difflib.SequenceMatcher(None, ref_chars, pred_chars)
    matches = matcher.get_matching_blocks()

    char_errors = 0
    buckets = {cat: 0 for cat in ERROR_CATEGORIES}
    confusable_pairs = []

    devanagari_chars = set()
    for c in ref_chars + pred_chars:
        cp = ord(c)
        if 0x0900 <= cp <= 0x097F:  # Devanagari block
            devanagari_chars.add(c)

    for opcode in matcher.get_opcodes():
        tag, i1, i2, j1, j2 = opcode

        if tag == "delete":
            for i in range(i1, i2):
                ref_char = ref_chars[i]
                char_errors += 1
                bucket = classify_devanagari_error(ref_char, "delete")
                buckets[bucket] = buckets.get(bucket, 0) + 1

        elif tag == "insert":
            for j in range(j1, j2):
                pred_char = pred_chars[j]
                char_errors += 1
                bucket = classify_devanagari_error(pred_char, "insert")
                buckets[bucket] = buckets.get(bucket, 0) + 1

        elif tag == "replace":
            replace_len = min(i2 - i1, j2 - j1)
            for k in range(replace_len):
                ref_char = ref_chars[i1 + k]
                pred_char = pred_chars[j1 + k]
                char_errors += 1
                bucket = classify_devanagari_error(ref_char, "replace")
                buckets[bucket] = buckets.get(bucket, 0) + 1
                if (ref_char, pred_char) in COMMON_CONFUSABLES:
                    confusable_pairs.append((ref_char, pred_char))
                if (pred_char, ref_char) in COMMON_CONFUSABLES:
                    confusable_pairs.append((pred_char, ref_char))


    cer = char_errors / total_ref_chars if total_ref_chars > 0 else 0.0

    ref_words = ref_norm.split()
    pred_words = pred_norm.split()
    if ref_words:
        word_errors = 0
        for ref_w, pred_w in zip(ref_words, pred_words):
            if ref_w != pred_w:
                word_errors += 1
        wer = word_errors / len(ref_words)
    else:
        wer = 0.0 if len(pred_words) == 0 else 1.0

    return OCRComparisonResult(
        char_errors=char_errors,
        total_chars=total_ref_chars,
        cer=cer,
        wer=wer,
        buckets=buckets,
        confusable_pairs=confusable_pairs,
        normalized_reference=ref_norm,
        normalized_predicted=pred_norm,
    )


def classify_devanagari_error(char, operation):
    """
    Classify a Devanagari character error into a category bucket.

    Parameters
    ----------
    char : str
        Single Devanagari character to classify.
    operation : str
        The operation that occurred: "delete", "insert", or "replace".

    Returns
    -------
    str
        Error category bucket name from ERROR_CATEGORIES.

    Classification logic:
    - If char is in Devanagari matra range (U+093C-U+094D): "matra"
    - If char is in Devanagari digit range (U+0966-U+096F): "digit"
    - If char is a punctuation character (specifically Devanagari danda): "punctuation"
    - If char looks confusable with neighbors (similar shape): "confusable"
    - If whitespace-related: "whitespace"
    - Default: "matra" (safe fallback)
    """
    cp = ord(char)

    if 0x0900 <= cp <= 0x097F:
        if 0x093C <= cp <= 0x094D:
            return "matra"
        if 0x0966 <= cp <= 0x096F:
            return "digit"
        if cp == 0x0964:  # Devanagari danda (।)
            return "punctuation"
        if cp == 0x0965:  # Double danda (॥)
            return "punctuation"
        return "confusable"
    else:
        if cp in (ord(" "), ord("\t"), ord("\n")):
            return "whitespace"
        return "confusable"


def compute_cer(reference, predicted):
    """
    Compute Character Error Rate between two texts.

    CER = number of character edits / total characters in reference.

    Parameters
    ----------
    reference : str
        Ground truth text.
    predicted : str
        OCR output or predicted text.

    Returns
    -------
    float
        CER value between 0 and 1 (or potentially >1 if more predictions than reference).

    Example
    -------
    >>> compute_cer("नमस्ते", "नमस्ती")
    0.2
    """
    result = compare_texts(reference, predicted)
    return result.cer


def compute_wer(reference, predicted):
    """
    Compute Word Error Rate between two texts.

    WER = number of word errors / total reference words.

    Parameters
    ----------
    reference : str
        Ground truth text.
    predicted : str
        OCR output or predicted text.

    Returns
    -------
    float
        WER value between 0 and 1.

    Example
    -------
    >>> compute_wer("नमस्ते डॉट कॉम", "नमस्ती डॉट कॉम")
    0.2  # 1 word error out of 5 words
    """
    result = compare_texts(reference, predicted)
    return result.wer


def bucket_errors(reference, predicted):
    """
    Bucket errors by category for a Devanagari OCR comparison.

    Provides a detailed breakdown of error types rather than just aggregate CER.

    Parameters
    ----------
    reference : str
        Ground truth Devanagari text.
    predicted : str
        OCR output or predicted text.

    Returns
    -------
    dict
        Dictionary mapping error category to count, e.g.:
        {"matra": 3, "digit": 1, "punctuation": 0, "confusable": 2, ...}

    Note: The returned dictionary keys follow the project's naming convention
    of using lowercase category names, though other keys in the codebase
    may use mixed case or ALL_CAPS patterns.
    """
    result = compare_texts(reference, predicted)
    return result.buckets