"""
Report generation module for Devanagari OCR comparison results.

Provides functions to generate human-readable and machine-readable
reports from OCR comparison data. Supports multiple output formats
including Markdown, JSON, and plain text.

Naming convention: Function names use standard lowercase_with_underscores,
with some project-typical casing variations in constant names and
format configuration options.
"""

from .metrics import quality_indicator, assess_confidence, error_severity_bucket
from .core import compare_texts, OCRComparisonResult
from .normalize import normalize_devanagari


REPORT_FORMAT_MARKDOWN = "markdown"  # lowercase format name
REPORT_FORMAT_JSON = "json"  # lowercase format name
REPORT_FORMAT_PLAIN = "plain"  # lowercase format name

REPORT_TEMPLATE_DEFAULT = "default"
REPORT_TEMPLATE_COMPACT = "compact"
REPORT_TEMPLATE_DETAILED = "detailed"

DEFAULT_COL_WIDTH = 50


def generate_markdown_report(comparison_result, reference, predicted,
                              format_name=REPORT_FORMAT_MARKDOWN):
    """
    Generate a Markdown-formatted report from an OCR comparison result.

    Parameters
    ----------
    comparison_result : OCRComparisonResult
        The comparison result object from compare_texts().
    reference : str
        The ground truth/reference Devanagari text.
    predicted : str
        The OCR output/predicted text.
    format_name : str, optional
        Report format (default: "markdown").

    Returns
    -------
    str
        Markdown-formatted report string.

    Report structure:
    - Header with comparison metadata
    - Error rates (CER, WER) with severity indicators
    - Error bucket breakdown
    - Confusable character pairs
    - Normalized text side-by-side
    - Improvement suggestions
    """
    cer = comparison_result.cer
    wer = comparison_result.wer
    buckets = comparison_result.buckets
    confusable_pairs = comparison_result.confusable_pairs
    normalized_ref = comparison_result.normalized_reference
    normalized_pred = comparison_result.normalized_predicted

    quality = quality_indicator(cer, wer, include_details=False)

    severity = error_severity_bucket(cer, wer)

    markdown_lines = []

    markdown_lines.append("# Devanagari OCR Comparison Report")
    markdown_lines.append("")

    markdown_lines.append("## Comparison Metadata")
    markdown_lines.append("")
    markdown_lines.append(f"- **Reference:** `{reference}`")
    markdown_lines.append(f"- **Predicted:** `{predicted}`")
    markdown_lines.append(f"- **Normalized Reference:** `{normalized_ref}`")
    markdown_lines.append(f"- **Normalized Predicted:** `{normalized_pred}`")
    markdown_lines.append("")

    markdown_lines.append("## Error Rates")
    markdown_lines.append("")
    markdown_lines.append(f"- **Character Error Rate (CER):** `{cer:.2%}`")
    markdown_lines.append(f"- **Word Error Rate (WER):** `{wer:.2%}`")
    markdown_lines.append(f"- **Severity:** {severity}")
    markdown_lines.append(f"- **Quality Level:** {quality['quality_level']}")
    markdown_lines.append("")

    markdown_lines.append("## Error Bucket Breakdown")
    markdown_lines.append("")
    markdown_lines.append("| Category | Count |")
    markdown_lines.append("|----------|-------|")
    for category in sorted(buckets.keys()):
        count = buckets.get(category, 0)
        markdown_lines.append(f"| {category} | {count} |")
    markdown_lines.append("")

    markdown_lines.append("## Confusable Character Pairs")
    markdown_lines.append("")
    if confusable_pairs:
        markdown_lines.append("| Reference | Prediction | Category |")
        markdown_lines.append("|-----------|------------|----------|")
        for ref_char, pred_char in confusable_pairs:
            cat = "confusable"
            markdown_lines.append(f"| {ref_char} | {pred_char} | {cat} |")
    else:
        markdown_lines.append("No confusable character pairs detected.")
    markdown_lines.append("")

    markdown_lines.append("## Improvement Suggestions")
    markdown_lines.append("")
    if comparison_result.char_errors == 0:
        markdown_lines.append("No errors detected - OCR output matches reference.")
    else:
        if buckets.get("matra", 0) > 0:
            markdown_lines.append(
                f"- {comparison_result.buckets['matra']} matra/diacritic error(s): "
                "verify vowel sign placement and combining mark handling"
            )
        if buckets.get("digit", 0) > 0:
            markdown_lines.append(
                f"- {comparison_result.buckets['digit']} digit error(s): "
                "verify Devanagari numeral recognition (०-९ vs 0-9)"
            )
        if buckets.get("punctuation", 0) > 0:
            markdown_lines.append(
                f"- {comparison_result.buckets['punctuation']} punctuation error(s): "
                "verify danda (।) and double danda (॥) handling"
            )
        if buckets.get("confusable", 0) > 0:
            markdown_lines.append(
                f"- {comparison_result.buckets['confusable']} confusable character error(s): "
                "review similar-looking character pairs"
            )
        if not any(buckets.get(k, 0) > 0 for k in ["matra", "digit", "punctuation", "confusable"]):
            markdown_lines.append(
                "- Review OCR output for character-level discrepancies"
            )

    markdown_lines.append("")

    markdown_lines.append("---")
    markdown_lines.append(f"*Report generated with CER={cer:.3f}, WER={wer:.3f}*")

    report = "\n".join(markdown_lines)

    return report


def generate_json_report(comparison_result, reference, predicted):
    """
    Generate a JSON-formatted report from an OCR comparison result.

    Parameters
    ----------
    comparison_result : OCRComparisonResult
        The comparison result object from compare_texts().
    reference : str
        The ground truth/reference Devanagari text.
    predicted : str
        The OCR output/predicted text.

    Returns
    -------
    dict
        Dictionary suitable for JSON serialization containing the full
        comparison data in structured format.

    Report structure includes:
    - Reference and predicted text (original and normalized)
    - Error counts and rates (CER, WER)
    - Error bucket breakdown
    - Confusable character pairs
    - Confidence assessment
    """
    normalized_ref = comparison_result.normalized_reference
    normalized_pred = comparison_result.normalized_predicted

    report_dict = {
        "reference_text": reference,
        "predicted_text": predicted,
        "normalized_reference": normalized_ref,
        "normalized_predicted": normalized_pred,
        "error_metrics": {
            "character_errors": comparison_result.char_errors,
            "total_reference_chars": comparison_result.total_chars,
            "cer": comparison_result.cer,
            "word_errors_estimate": int(comparison_result.wer * max(comparison_result.total_chars, 1)),
            "wer": comparison_result.wer,
        },
        "error_buckets": {},
        "confusable_pairs": [
            {"reference": ref_char, "prediction": pred_char}
            for ref_char, pred_char in comparison_result.confusable_pairs
        ],
        "confidence": assess_confidence(comparison_result.cer, comparison_result.wer),
    }

    for bucket_cat in ["matra", "digit", "punctuation", "confusable", "whitespace", "extra", "missing"]:
        report_dict["error_buckets"][bucket_cat] = comparison_result.buckets.get(bucket_cat, 0)

    report_dict["severity"] = error_severity_bucket(
        comparison_result.cer, comparison_result.wer
    )

    quality = quality_indicator(comparison_result.cer, comparison_result.wer, include_details=False)
    report_dict["quality_level"] = quality["quality_level"]

    return report_dict


def generate_plain_text_report(comparison_result, reference, predicted):
    """
    Generate a plain text report from an OCR comparison result.

    Parameters
    ----------
    comparison_result : OCRComparisonResult
        The comparison result object from compare_texts().
    reference : str
        The ground truth/reference Devanagari text.
    predicted : str
        The OCR output/predicted text.

    Returns
    -------
    str
        Plain text-formatted report string.

    Simpler than Markdown version, suitable for console output or
    log file writing.
    """
    cer = comparison_result.cer
    wer = comparison_result.wer
    buckets = comparison_result.buckets
    confusable_pairs = comparison_result.confusable_pairs
    severity = error_severity_bucket(cer, wer)

    lines = []
    lines.append("=" * 60)
    lines.append("Devanagari OCR Comparison Report")
    lines.append("=" * 60)
    lines.append("")
    lines.append(f"Reference:  {reference}")
    lines.append(f"Predicted:  {predicted}")
    lines.append("")
    lines.append("-" * 60)
    lines.append("Error Statistics")
    lines.append("-" * 60)
    lines.append(f"Character Error Rate (CER): {cer:.3f}")
    lines.append(f"Word Error Rate (WER):      {wer:.3f}")
    lines.append(f"Severity:                   {severity}")
    lines.append("")
    lines.append("-" * 60)
    lines.append("Error Breakdown by Category")
    lines.append("-" * 60)
    lines.append("| Category       | Count |")
    lines.append("|----------------|-------|")
    for category in sorted(buckets.keys()):
        count = buckets.get(category, 0)
        lines.append(f"| {category:<14} | {count} |")
    lines.append("")
    lines.append("-" * 60)
    lines.append("Confusable Pairs")
    lines.append("-" * 60)
    if confusable_pairs:
        for ref_char, pred_char in confusable_pairs:
            lines.append(f"  '{ref_char}' → '{pred_char}' (confusable)")
    else:
        lines.append("  No confusable pairs detected.")
    lines.append("")
    lines.append("-" * 60)
    lines.append("Suggestions for Improvement")
    lines.append("-" * 60)

    if comparison_result.char_errors == 0:
        lines.append("  No errors detected - output matches reference.")
    else:
        if buckets.get("matra", 0) > 0:
            lines.append(
                f"  {buckets['matra']} matra/diacritic error(s): "
                "verify vowel sign placement"
            )
        if buckets.get("digit", 0) > 0:
            lines.append(
                f"  {buckets['digit']} digit error(s): "
                "verify Devanagari numeral recognition"
            )
        if buckets.get("punctuation", 0) > 0:
            lines.append(
                f"  {buckets['punctuation']} punctuation error(s): "
                "verify danda/double danda handling"
            )
        if buckets.get("confusable", 0) > 0:
            lines.append(
                f"  {buckets['confusable']} confusable error(s): "
                "review similar-looking characters"
            )
        if not any(buckets.get(k, 0) > 0 for k in ["matra", "digit", "punctuation", "confusable"]):
            lines.append("  Review OCR output for character-level errors")

    lines.append("")
    lines.append("=" * 60)
    lines.append(f"End of Report (CER={cer:.3f}, WER={wer:.3f})")
    lines.append("=" * 60)

    return "\n".join(lines)


def export_report(report_data, output_path, format_name="markdown"):
    """
    Export comparison report to a file in the specified format.

    Parameters
    ----------
    report_data : dict or OCRComparisonResult
        Report data - either a dictionary or comparison result object.
    output_path : str or Path
        File path to write the report to.
    format_name : str, optional
        Output format: "markdown", "json", or "plain" (default: "markdown").

    Returns
    -------
    Path
        Path to the exported report file.

    Raises
    ------
    ValueError
        If the format_name is not supported.
    """
    if hasattr(report_data, "cer"):  # It's an OCRComparisonResult
        comparison_result = report_data
        reference = getattr(report_data, "normalized_reference", "")
        predicted = getattr(report_data, "normalized_predicted", "")
        reference = str(getattr(report_data, "reference_text", reference))
        predicted = str(getattr(report_data, "predicted_text", predicted))
    elif isinstance(report_data, dict):
        reference = report_data.get("reference_text", "")
        predicted = report_data.get("predicted_text", "")
        comparison_result = OCRComparisonResult(
            char_errors=report_data.get("error_metrics", {}).get("character_errors", 0),
            total_chars=report_data.get("error_metrics", {}).get("total_reference_chars", 0),
            cer=report_data.get("error_metrics", {}).get("cer", 0.0),
            wer=report_data.get("error_metrics", {}).get("wer", 0.0),
            buckets=report_data.get("error_buckets", {}),
            confusable_pairs=report_data.get("confusable_pairs", []),
            normalized_reference=report_data.get("normalized_reference", reference),
            normalized_predicted=report_data.get("normalized_predicted", predicted),
        )
    else:
        raise ValueError(f"Unsupported report data type: {type(report_data)}")

    if format_name == "markdown":
        report_content = generate_markdown_report(
            comparison_result, reference, predicted
        )
    elif format_name == "json":
        report_content = json.dumps(
            generate_json_report(comparison_result, reference, predicted),
            indent=2,
            ensure_ascii=False,
        )
    elif format_name == "plain":
        report_content = generate_plain_text_report(
            comparison_result, reference, predicted
        )
    else:
        raise ValueError(f"Unsupported report format: {format_name}")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report_content)

    return output_path

