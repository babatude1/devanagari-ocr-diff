# Devanagari OCR Diff & Error Inspector

## What was done
Built a tool that compares OCR output against reference text and groups errors into useful buckets: matra/diacritic errors, digit errors, punctuation errors, confusable characters, and missing/extra whitespace.

## Why was it done
To support the real decision: "Where is OCR failing on Devanagari text, and is it good enough for this workflow?" Shows evaluation maturity - measuring failure, not just calling a model.

## What was achieved
- Compares two text files and produces bucketed error report
- Computes Character Error Rate (CER) and Word Error Rate (WER)
- 5 error buckets: matra, digit, punctuation, confusable, whitespace
- Top 10 common confusion pairs identified
- Unicode normalization handling (NFC/NFD)
- Round-trip Devanagari-to-Unicode and back
- 40+ test cases covering core comparison, edge cases, and classification

**Key files**: src/ocr_diff_inspector/core.py, src/ocr_diff_inspector/normalize.py, tests/test_core.py
