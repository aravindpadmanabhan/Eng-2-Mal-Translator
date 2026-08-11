"""Unicode-safe English and Malayalam preprocessing."""

from __future__ import annotations

import re
import unicodedata

from .config import MAX_CHARS

MALAYALAM_RE = re.compile(r"[\u0D00-\u0D7F]")
TOKEN_RE = re.compile(r"[\w\u0D00-\u0D7F]+(?:['’][\w]+)?|[^\w\s]", re.UNICODE)


def detect_language(text: str) -> str:
    malayalam = len(MALAYALAM_RE.findall(text))
    letters = sum(char.isalpha() for char in text)
    return "mal_Mlym" if letters and malayalam / letters >= 0.35 else "eng_Latn"


def normalize_text(text: str) -> str:
    if not text or not text.strip():
        raise ValueError("Enter non-empty source text")
    if len(text) > MAX_CHARS:
        raise ValueError(f"Input exceeds the {MAX_CHARS}-character limit")
    # NFC composes canonically equivalent Malayalam sequences without compatibility folding.
    return re.sub(r"[ \t]+", " ", unicodedata.normalize("NFC", text.strip()))


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text)

