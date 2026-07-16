from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Sequence


def tokenize(text: str) -> list[str]:
    return re.findall(
        r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold(), flags=re.UNICODE
    )


def edit_distance(reference: Sequence[str], hypothesis: Sequence[str]) -> int:
    previous = list(range(len(hypothesis) + 1))
    for row_index, ref_item in enumerate(reference, start=1):
        current = [row_index]
        for col_index, hyp_item in enumerate(hypothesis, start=1):
            substitution = previous[col_index - 1] + (ref_item != hyp_item)
            deletion = previous[col_index] + 1
            insertion = current[col_index - 1] + 1
            current.append(min(substitution, deletion, insertion))
        previous = current
    return previous[-1]


def word_error_rate(reference: str, hypothesis: str) -> float | None:
    ref_tokens = tokenize(reference)
    if not ref_tokens:
        return None
    return edit_distance(ref_tokens, tokenize(hypothesis)) / len(ref_tokens)


def character_error_rate(reference: str, hypothesis: str) -> float | None:
    reference_chars = list("".join(tokenize(reference)))
    if not reference_chars:
        return None
    hypothesis_chars = list("".join(tokenize(hypothesis)))
    return edit_distance(reference_chars, hypothesis_chars) / len(reference_chars)


def critical_term_recall(
    terms: list[str], hypothesis: str
) -> tuple[float | None, list[str]]:
    if not terms:
        return None, []
    normalized_hypothesis = " ".join(tokenize(hypothesis))
    padded_hypothesis = f" {normalized_hypothesis} "
    missing = [
        term
        for term in terms
        if f" {' '.join(tokenize(term))} " not in padded_hypothesis
    ]
    return (len(terms) - len(missing)) / len(terms), missing


def numeral_preservation(
    reference: str, hypothesis: str
) -> tuple[float | None, list[str]]:
    def canonicalize_digits(text: str) -> str:
        normalized: list[str] = []
        for character in unicodedata.normalize("NFKC", text):
            if character.isdigit():
                try:
                    normalized.append(str(unicodedata.digit(character)))
                    continue
                except (TypeError, ValueError):
                    pass
            normalized.append(character)
        return "".join(normalized)

    expected = re.findall(r"\d+(?:[.,]\d+)?", canonicalize_digits(reference))
    if not expected:
        return None, []
    observed = set(re.findall(r"\d+(?:[.,]\d+)?", canonicalize_digits(hypothesis)))
    missing = [number for number in expected if number not in observed]
    return (len(expected) - len(missing)) / len(expected), missing


def _script(character: str) -> str | None:
    codepoint = ord(character)
    if 0x0041 <= codepoint <= 0x007A:
        return "Latin"
    ranges = {
        "Devanagari": (0x0900, 0x097F),
        "Bengali": (0x0980, 0x09FF),
        "Gurmukhi": (0x0A00, 0x0A7F),
        "Gujarati": (0x0A80, 0x0AFF),
        "Odia": (0x0B00, 0x0B7F),
        "Tamil": (0x0B80, 0x0BFF),
        "Telugu": (0x0C00, 0x0C7F),
        "Kannada": (0x0C80, 0x0CFF),
        "Malayalam": (0x0D00, 0x0D7F),
    }
    for name, (start, end) in ranges.items():
        if start <= codepoint <= end:
            return name
    return None


def script_distribution(text: str) -> dict[str, float]:
    counts = Counter(
        filter(None, (_script(character) for character in text if character.isalpha()))
    )
    total = sum(counts.values())
    if not total:
        return {}
    return {name: round(count / total, 4) for name, count in sorted(counts.items())}
