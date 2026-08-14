"""Explainable bilingual NER, relation, event, and temporal baseline."""

from __future__ import annotations

import re
from datetime import date, timedelta

from ..schemas import Entity, Event, Relation, TemporalExpression, TextSpan

ENTITY_TERMS = {
    "PERSON": [
        "Anita", "Ravi", "Narendra Modi", "Pinarayi Vijayan", "Oommen Chandy",
        "Manmohan Singh", "Rahul Gandhi", "Sonia Gandhi", "Amit Shah",
        "അനിത", "രവി", "നരേന്ദ്ര മോദി", "പിണറായി വിജയൻ", "ഉമ്മൻ ചാണ്ടി",
    ],
    "LOCATION": [
        "Kerala", "Kochi", "India", "Delhi", "New Delhi", "Thiruvananthapuram",
        "Kozhikode", "Thrissur", "Kannur", "Kollam", "Alappuzha", "Palakkad",
        "Mumbai", "Chennai", "Bangalore", "Hyderabad", "Kolkata", "South Asia",
        "കേരളം", "കൊച്ചി", "ഇന്ത്യ", "ഡൽഹി", "ന്യൂ ഡൽഹി", "തിരുവനന്തപുരം",
        "കോഴിക്കോട്", "തൃശ്ശൂർ", "കണ്ണൂർ", "കൊല്ലം", "ആലപ്പുഴ", "പാലക്കാട്",
        "മുംബൈ", "ചെന്നൈ", "ബംഗളൂരു",
    ],
    "ORGANIZATION": [
        "United Nations", "Kerala University", "ISRO", "WHO", "World Health Organization",
        "Indian National Congress", "BJP", "CPI", "Reserve Bank of India", "RBI",
        "Supreme Court", "High Court", "AIIMS", "IIT",
        "ഐക്യരാഷ്ട്ര സഭ", "കേരള സർവകലാശാല", "സർക്കാർ", "ഇസ്‌റോ",
        "ലോകാരോഗ്യ സംഘടന", "സുപ്രീം കോടതി", "ഹൈക്കോടതി",
    ],
}
RELATIONS = {
    # English triggers
    "met": "MET_WITH", "met with": "MET_WITH", "held talks with": "MET_WITH",
    "visited": "VISITED", "travelled to": "VISITED", "arrived in": "VISITED",
    "signed": "SIGNED_WITH", "co-signed": "SIGNED_WITH", "inked": "SIGNED_WITH",
    "launched": "LAUNCHED", "inaugurated": "LAUNCHED", "unveiled": "LAUNCHED", "introduced": "LAUNCHED",
    "attended": "ATTENDED", "participated in": "ATTENDED",
    "appointed": "APPOINTED_AT", "elected": "APPOINTED_AT", "joined": "APPOINTED_AT",
    "partnered with": "PARTNERED_WITH", "collaborated with": "PARTNERED_WITH", "agreed with": "PARTNERED_WITH",
    # Malayalam triggers
    "കണ്ടുമുട്ടി": "MET_WITH", "കൂടിക്കണ്ടു": "MET_WITH",
    "സന്ദർശിച്ചു": "VISITED", "എത്തിച്ചേർന്നു": "VISITED",
    "ഒപ്പുവച്ചു": "SIGNED_WITH",
    "ആരംഭിച്ചു": "LAUNCHED", "ഉദ്ഘാടനം": "LAUNCHED", "അനാച്ഛാദനം": "LAUNCHED",
    "പങ്കെടുത്തു": "ATTENDED",
    "നിയമിക്കപ്പെട്ടു": "APPOINTED_AT",
    "സഹകരിച്ചു": "PARTNERED_WITH", "ധാരണാപത്രം": "PARTNERED_WITH",
}
EVENTS = {
    # English triggers
    "met": "MEETING", "meeting": "MEETING", "talks": "MEETING", "discussion": "MEETING",
    "conference": "CONFERENCE", "summit": "CONFERENCE", "seminar": "CONFERENCE",
    "visited": "VISIT", "visit": "VISIT", "toured": "VISIT", "travelled": "VISIT",
    "announced": "ANNOUNCEMENT", "declared": "ANNOUNCEMENT", "confirmed": "ANNOUNCEMENT", "stated": "ANNOUNCEMENT",
    "launched": "LAUNCH", "inaugurated": "LAUNCH", "unveiled": "LAUNCH", "introduced": "LAUNCH",
    "signed": "SIGNING", "ratified": "SIGNING", "inked": "SIGNING",
    "opened": "OPENING", "established": "OPENING", "founded": "OPENING",
    "appointed": "APPOINTMENT", "elected": "APPOINTMENT", "nominated": "APPOINTMENT",
    "agreed": "AGREEMENT", "partnered": "AGREEMENT", "collaborated": "AGREEMENT",
    "invested": "INVESTMENT", "allocated": "INVESTMENT", "funded": "INVESTMENT",
    # Malayalam triggers
    "കണ്ടുമുട്ടി": "MEETING", "യോഗം": "MEETING", "ചർച്ച": "MEETING",
    "ഉച്ചകോടി": "CONFERENCE", "സമ്മേളനം": "CONFERENCE",
    "സന്ദർശിച്ചു": "VISIT",
    "പ്രഖ്യാപിച്ചു": "ANNOUNCEMENT", "അറിയിച്ചു": "ANNOUNCEMENT",
    "ആരംഭിച്ചു": "LAUNCH", "ഉദ്ഘാടനം": "LAUNCH", "അനാച്ഛാദനം": "LAUNCH",
    "ഒപ്പുവച്ചു": "SIGNING",
    "തുറന്നു": "OPENING",
    "നിയമിക്കപ്പെട്ടു": "APPOINTMENT",
    "സമ്മതിച്ചു": "AGREEMENT", "ധാരണാപത്രം": "AGREEMENT",
    "നിക്ഷേപിച്ചു": "INVESTMENT",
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

