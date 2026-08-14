"""Hybrid extractor: spaCy ML NER for English, bilingual rule-based for Malayalam.

For English (Latin-script) input, spaCy entities are extracted first and
non-overlapping rule-based hits are merged in for broader coverage.
For Malayalam input (non-Latin), only the bilingual rule-based extractor runs.
Falls back silently to pure rule-based if en_core_web_sm is not installed.
Times, relations, and events always use the bilingual rule-based approach.
"""

from __future__ import annotations

import re

from ..schemas import Entity, Event, Relation, TemporalExpression
from .rules import RuleBasedExtractor
from .spacy_ner import spacy_available, spacy_ner

_LATIN_RE = re.compile(r"[a-zA-Z]")


def _has_latin(text: str) -> bool:
    """True when the first 300 characters contain Latin script (English text)."""
    return bool(_LATIN_RE.search(text[:300]))


class HybridExtractor(RuleBasedExtractor):
    """Extends RuleBasedExtractor with spaCy ML NER for English input."""

    name = "hybrid-spacy-rules-v1"

    def _entities(self, text: str, side: str) -> list[Entity]:
        rule_ents = super()._entities(text, side)

        if not _has_latin(text) or not spacy_available():
            return rule_ents

        spacy_ents = spacy_ner(text, side, id_offset=0)
        if not spacy_ents:
            return rule_ents

        # Rule-based entities take precedence for known bilingual terms;
        # spaCy adds coverage for entities not in the curated wordlist.
        occupied: set[int] = set()
        merged: list[Entity] = []
        for ent in rule_ents:
            merged.append(Entity(
                ent.text, ent.start, ent.end, ent.label,
                ent.confidence, ent.text_side, f"ent-{len(merged) + 1}",
            ))
            occupied.update(range(ent.start, ent.end))
        for ent in spacy_ents:
            if any(i in occupied for i in range(ent.start, ent.end)):
                continue
            merged.append(Entity(
                ent.text, ent.start, ent.end, ent.label,
                ent.confidence, ent.text_side, f"ent-{len(merged) + 1}",
            ))
        return merged
