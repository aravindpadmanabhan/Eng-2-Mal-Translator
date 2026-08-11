#!/usr/bin/env python3
"""Measure repeatable local pipeline latency; does not invent quality scores."""

from __future__ import annotations

import json
import platform
import statistics
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nlpa_a2.pipeline import NLPipeline
from nlpa_a2.translation import IndicTrans2Translator

SAMPLES = [
    ("Anita visited Kochi today and launched a new health project.", "eng_Latn", "mal_Mlym"),
    ("അനിത ഇന്ന് കൊച്ചി സന്ദർശിച്ചു ഒപ്പം പുതിയ ആരോഗ്യ പദ്ധതി ആരംഭിച്ചു.", "mal_Mlym", "eng_Latn"),
]


def main() -> None:
    pipeline = NLPipeline(IndicTrans2Translator(local_files_only=True))
    cold_by_direction = {}
    for text, source, target in SAMPLES:
        started = perf_counter()
        pipeline.process(text, source, target)
        cold_by_direction[f"{source}->{target}"] = round((perf_counter() - started) * 1000, 3)
    timings = []
    for _ in range(3):
        for text, source, target in SAMPLES:
            started = perf_counter()
            pipeline.process(text, source, target)
            timings.append((perf_counter() - started) * 1000)
    report = {
        "python": platform.python_version(), "platform": platform.platform(),
        "cold_load_and_inference_ms": cold_by_direction,
        "warm_runs": len(timings), "warm_mean_ms": round(statistics.mean(timings), 3),
        "warm_median_ms": round(statistics.median(timings), 3), "warm_p95_ms": round(sorted(timings)[int(len(timings)*0.95)-1], 3),
        "model": pipeline.translator.name,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
