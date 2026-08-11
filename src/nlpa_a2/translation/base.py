"""Shared translation contract and output type."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(slots=True)
class TranslationOutput:
    text: str
    source_tokens: list[str]
    target_tokens: list[str]
    links: list[tuple[int, int, float]]
    unknown_tokens: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    model_name: str = "unknown"
    alignment_method: str = "unspecified"


class Translator(Protocol):
    name: str

    def translate(self, text: str, source: str, target: str) -> TranslationOutput: ...

