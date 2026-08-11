"""Explainable bilingual NER, relation, event, and temporal baseline."""

from __future__ import annotations

import re
from datetime import date, timedelta

from ..schemas import Entity, Event, Relation, TemporalExpression, TextSpan

ENTITY_TERMS = {
    "PERSON": ["Anita", "Ravi", "Narendra Modi", "അനിത", "രവി", "നരേന്ദ്ര മോദി"],
    "LOCATION": ["Kerala", "Kochi", "India", "Delhi", "New Delhi", "കേരളം", "കൊച്ചി", "ഇന്ത്യ", "ഡൽഹി", "ന്യൂ ഡൽഹി", "തിരുവനന്തപുരം"],
    "ORGANIZATION": ["United Nations", "Kerala University", "ഐക്യരാഷ്ട്ര സഭ", "കേരള സർവകലാശാല", "സർക്കാർ"],
}
RELATIONS = {
    "met": "MET_WITH", "കണ്ടുമുട്ടി": "MET_WITH", "visited": "VISITED", "സന്ദർശിച്ചു": "VISITED",
    "signed": "SIGNED_WITH", "ഒപ്പുവച്ചു": "SIGNED_WITH", "launched": "LAUNCHED", "ആരംഭിച്ചു": "LAUNCHED",
}
EVENTS = {
    "met": "MEETING", "കണ്ടുമുട്ടി": "MEETING", "visited": "VISIT", "സന്ദർശിച്ചു": "VISIT",
    "announced": "ANNOUNCEMENT", "പ്രഖ്യാപിച്ചു": "ANNOUNCEMENT", "launched": "LAUNCH", "ആരംഭിച്ചു": "LAUNCH",
    "signed": "SIGNING", "ഒപ്പുവച്ചു": "SIGNING", "opened": "OPENING", "തുറന്നു": "OPENING",
}
DATE_RE = re.compile(r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2}|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4})\b", re.I)
RELATIVE = {"today": 0, "tomorrow": 1, "yesterday": -1, "ഇന്ന്": 0, "നാളെ": 1, "ഇന്നലെ": -1}


class RuleBasedExtractor:
    name = "bilingual-rules-v1"

    def extract(self, text: str, text_side: str = "source") -> tuple[list[Entity], list[Relation], list[TemporalExpression], list[Event]]:
        entities = self._entities(text, text_side)
        times = self._times(text, text_side)
        relations = self._relations(text, entities)
        events = self._events(text, text_side, entities, times)
        return entities, relations, times, events

    def _entities(self, text: str, side: str) -> list[Entity]:
        candidates: list[tuple[int, int, str, str]] = []
        for label, terms in ENTITY_TERMS.items():
            for term in terms:
                for match in re.finditer(re.escape(term), text, re.I):
                    candidates.append((match.start(), match.end(), match.group(), label))
        result: list[Entity] = []
        occupied: set[int] = set()
        for start, end, value, label in sorted(candidates, key=lambda x: (x[0], -(x[1] - x[0]))):
            if any(index in occupied for index in range(start, end)):
                continue
            result.append(Entity(value, start, end, label, 0.9, side, f"ent-{len(result)+1}"))
            occupied.update(range(start, end))
        return result

    def _times(self, text: str, side: str) -> list[TemporalExpression]:
        spans: list[TemporalExpression] = []
        for match in DATE_RE.finditer(text):
            spans.append(TemporalExpression(match.group(), match.start(), match.end(), "DATE", 0.95, side, f"time-{len(spans)+1}", match.group()))
        for term, delta in RELATIVE.items():
            for match in re.finditer(rf"(?<!\w){re.escape(term)}(?!\w)", text, re.I):
                normalized = (date.today() + timedelta(days=delta)).isoformat()
                spans.append(TemporalExpression(match.group(), match.start(), match.end(), "RELATIVE_DATE", 0.9, side, f"time-{len(spans)+1}", normalized))
        return sorted(spans, key=lambda item: item.start)

    def _relations(self, text: str, entities: list[Entity]) -> list[Relation]:
        result: list[Relation] = []
        for trigger, predicate in RELATIONS.items():
            for match in re.finditer(re.escape(trigger), text, re.I):
                before = [e for e in entities if e.end <= match.start()]
                after = [e for e in entities if e.start >= match.end()]
                if before and after:
                    subject, obj = before[-1], after[0]
                    result.append(Relation(f"rel-{len(result)+1}", subject.id, predicate, obj.id, 0.78, "nearest-entity-trigger-rule"))
        return result

    def _events(self, text: str, side: str, entities: list[Entity], times: list[TemporalExpression]) -> list[Event]:
        result: list[Event] = []
        for trigger, event_type in EVENTS.items():
            for match in re.finditer(re.escape(trigger), text, re.I):
                participants = sorted(entities, key=lambda e: abs(e.start - match.start()))[:2]
                linked_times = sorted(times, key=lambda t: abs(t.start - match.start()))[:1]
                result.append(Event(
                    f"event-{len(result)+1}",
                    TextSpan(match.group(), match.start(), match.end(), "EVENT_TRIGGER", 0.85, side),
                    event_type, [e.id for e in participants], [t.id for t in linked_times], 0.8,
                    "bilingual-trigger-nearest-link-rule",
                ))
        return result

