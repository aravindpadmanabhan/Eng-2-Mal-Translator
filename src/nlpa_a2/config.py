"""Application configuration and language constants."""

from __future__ import annotations

import os

LANGUAGES = {"English": "eng_Latn", "Malayalam": "mal_Mlym"}
MAX_CHARS = int(os.getenv("NLPA_MAX_CHARS", "5000"))
