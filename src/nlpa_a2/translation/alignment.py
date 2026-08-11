"""Construct an honest lexical-probability alignment matrix."""

from __future__ import annotations

from ..schemas import Alignment
from .base import TranslationOutput


def build_alignment(output: TranslationOutput) -> Alignment:
    scores = [[0.0 for _ in output.target_tokens] for _ in output.source_tokens]
    for source_index, target_index, score in output.links:
        scores[source_index][target_index] = max(scores[source_index][target_index], score)
    return Alignment(output.source_tokens, output.target_tokens, scores, output.alignment_method)
