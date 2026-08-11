#!/usr/bin/env python3
"""Preload both gated AI4Bharat checkpoints after Hugging Face login."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nlpa_a2.translation import IndicTrans2Translator, ModelUnavailableError


def main() -> int:
    try:
        names = IndicTrans2Translator().warm_up()
    except ModelUnavailableError as exc:
        print(exc, file=sys.stderr)
        return 2
    print("AI4Bharat checkpoints ready:")
    for name in names:
        print(f"- {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
