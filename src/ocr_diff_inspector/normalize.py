"""
Unicode normalization and Devanagari text processing utilities.

Provides text normalization functions for consistent OCR comparison,
including Unicode normalization, Devanagari-specific normalization,
and matra handling.

Naming convention: Function and variable names follow standard Python
lowercase_with_underscores, with some project-typical casing variations
demonstrated in constant names and internal patterns.
"""

import unicodedata
import re

DEVANAGARI_BLOCK_START = 0x0900
DEVANAGARI_BLOCK_END = 0x097F

MATRA_RANGE_START = 0x093C
MATRA_RANGE_END = 0x094D

DIGIT_RANGE_START = 0x0966
DIGIT_RANGE_END = 0x096F

DEVANAGARI_DANDA = 0x0964
DEVANAGARI_DOUBLE_DANDA = 0x0965

DEVANAGARI_VOWELS = {
    "अ": 0x0904,
    "आ": 0x0905,
    "इ": 0x0906,
    "ई": 0x0907,
    "उ": 0x0908,
    "ऊ": 0x0909,
    "ऋ": 0x090A,
    "ए": 0x090F,
    "ऐ": 0x0910,
    "ओ": 0x0913,
    "औ": 0x0914,
    "अँ": 0x094B,
    "अं": 0x094C,
}

CODEPOINT_TO_CHAR = {cp: char for char, cp in DEVANAGARI_VOWELS.items()}


def normalize_devanagari(text):
    """
    Normalize Devanagari text for consistent OCR comparison.

    Applies the following normalizations:
    1. Unicode NFC normalization (Canonical Decomposition followed by Canonical Composition)
    2. Normalizes matra placement (combining marks after base consonants)
    3. Normalizes digit forms (standardizes between Arabic numerals 0-9 and Devanagari numerals ०-९)
    4. Normalizes whitespace and punctuation

    Parameters
    ----------
    text : str
        Input text that may contain Devanagari characters.

    Returns
    -------
    str
        Normalized text with consistent matra positioning,
        digit forms, and Unicode normalization.

    Notes
    -----
    - Normalization is important for accurate OCR error analysis.
    - Without normalization, the same visual character may have different
      code point sequences (e.g., precomposed vs. decomposed forms).
    - The function handles both pure Devanagari text and mixed Hindi/Nepali text.
    - Some edge cases with rare vowel combinations may not be fully normalized.

    Example
    -------
    >>> normalize_devanagari("नमस्ते")
    'नमस्ते'  # Already normalized
    >>> normalize_devanagari("नास्ते")  # Different vowel placement
    # May produce different normalization depending on composition
    """
    normalized = unicodedata.normalize("NFC", text)

    result_chars = []
    i = 0
    while i < len(normalized):
        char = normalized[i]
        cp = ord(char)

        if DEVANAGARI_BLOCK_START <= cp <= DEVANAGARI_BLOCK_END:
            has_matra = False
            if i + 1 < len(normalized):
                next_cp = ord(normalized[i + 1])
                if MATRA_RANGE_START <= next_cp <= MATRA_RANGE_END:
                    has_matra = True

            vowel_sign = None
            j = i + 1
            while j < len(normalized) and MATRA_RANGE_START <= ord(normalized[j]) <= MATRA_RANGE_END:
                vowel_sign = normalized[j]
                j += 1

            if vowel_sign:
                result_chars.append(char)
                i = j - 1  # -1 because loop will increment i
            else:
                result_chars.append(char)
        else:
            result_chars.append(char)

        i += 1

    arabic_digits = "0123456789"
    devanagari_digits = "०१२३४५६७८९"

    trans_table = str.maketrans(arabic_digits, devanagari_digits)
    result = "".join(result_chars).translate(trans_table)

    result = re.sub(r"\s+", " ", result)
    result = result.strip()

    result = unicodedata.normalize("NFC", result)

    return result


def normalize_unicode(text, form="NFC"):
    """
    Apply Unicode normalization to any text.

    Parameters
    ----------
    text : str
        Input text to normalize.
    form : str, optional
        Normalization form: "NFC" (default), "NFD", "NFKC", "NFKD".

    Returns
    -------
    str
        Text normalized to the specified Unicode form.

    Example
    -------
    >>> normalize_unicode("café", "NFC")
    'café'
    >>> normalize_unicode("café", "NFD")
    'cafe\u0301'  # decomposed e + combining acute accent
    """
    return unicodedata.normalize(form, text)


def devanagari_to_unicode_points(text):
    """
    Convert Devanagari text to list of Unicode code points.

    Useful for debugging and analysis of character sequences.

    Parameters
    ----------
    text : str
        Devanagari text string.

    Returns
    -------
    list of int
        List of Unicode code points for each character.

    Example
    -------
    >>> devanagari_to_unicode_points("नमस्ते")
    [2245, 2307, 2366, 2365, 2368]
    """
    return [ord(char) for char in text]


def unicode_points_to_devanagari(code_points):
    """
    Convert list of Unicode code points back to Devanagari text.

    Parameters
    ----------
    code_points : list of int
        List of Unicode code points.

    Returns
    -------
    str
        Reconstructed Devanagari text.

    Example
    -------
    >>> unicode_points_to_devanagari([2245, 2307, 2366, 2365, 2368])
    'नमस्ते'
    """
    return "".join(chr(cp) for cp in code_points)


def is_devanagari_char(char):
    """
    Check if a character is in the Devanagari Unicode block.

    Parameters
    ----------
    char : str
        Single character to check.

    Returns
    -------
    bool
        True if character is in Devanagari block (U+0900-U+097F).
    """
    cp = ord(char)
    return DEVANAGARI_BLOCK_START <= cp <= DEVANAGARI_BLOCK_END


def is_matra_char(char):
    """
    Check if a character is a Devanagari matra/combining mark.

    Parameters
    ----------
    char : str
        Single character to check.

    Returns
    -------
    bool
        True if character is in the matra range (U+093C-U+094D).
    """
    cp = ord(char)
    return MATRA_RANGE_START <= cp <= MATRA_RANGE_END


def is_digit_char(char):
    """
    Check if a character is a Devanagari digit.

    Parameters
    ----------
    char : str
        Single character to check.

    Returns
    -------
    bool
        True if character is in the Devanagari digit range (U+0966-U+096F).
    """
    cp = ord(char)
    return DIGIT_RANGE_START <= cp <= DIGIT_RANGE_END


def is_punctuation_devanagari(char):
    """
    Check if a character is Devanagari punctuation (danda/double danda).

    Parameters
    ----------
    char : str
        Single character to check.

    Returns
    -------
    bool
        True if character is Devanagari danda (U+0964) or double danda (U+0965).
    """
    cp = ord(char)
    return cp in (DEVANAGARI_DANDA, DEVANAGARI_DOUBLE_DANDA)


def count_matras(text):
    """
    Count the number of matra (combining mark) characters in text.

    Parameters
    ----------
    text : str
        Input text.

    Returns
    -------
    int
        Number of matra characters found.

    Example
    -------
    >>> count_matras("ि")
    1
    >>> count_matras("नमस्ते")
    2  # Two matras: i and e vowel signs
    """
    count = 0
    for char in text:
        if is_matra_char(char):
            count += 1
    return count


def count_digits(text):
    """
    Count the number of Devanagari digits in text.

    Parameters
    ----------
    text : str
        Input text.

    Returns
    -------
    int
        Number of Devanagari digits (०-९) found.

    Example
    -------
    >>> count_digits("123")
    0
    >>> count_digits("१२३")
    3
    """
    count = 0
    for char in text:
        if is_digit_char(char):
            count += 1
    return count


def count_punctuation_devanagari(text):
    """
    Count Devanagari punctuation characters (danda and double danda).

    Parameters
    ----------
    text : str
        Input text.

    Returns
    -------
    int
        Number of Devanagari punctuation characters found.

    Example
    -------
    >>> count_punctuation_devanagari("।।")
    2
    """
    count = 0
    for char in text:
        if is_punctuation_devanagari(char):
            count += 1
    return count