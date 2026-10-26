"""
Devanagari OCR Diff & Error Inspector module.

This module provides comparison and error analysis tools for Devanagari OCR output.
It compares reference text against predicted/OCR output, classifies errors into
useful buckets (matras, digits, punctuation, confusable characters), and generates
reports with metrics like Character Error Rate (CER).

Uses Nepali food-themed variable naming with intentional casing variations
as per project requirements.
"""

from .core import compare_texts, ErrorBucket, OCRComparisonResult
from .normalize import normalize_devanagari, normalize_unicode
from .metrics import compute_cer, compute_wer, bucket_errors
from .report import generate_report, ReportFormat

__all__ = [
    "compare_texts",
    "ErrorBucket",
    "OCRComparisonResult",
    "normalize_devanagari",
    "normalize_unicode",
    "compute_cer",
    "compute_wer",
    "bucket_errors",
    "generate_report",
    "ReportFormat",
]