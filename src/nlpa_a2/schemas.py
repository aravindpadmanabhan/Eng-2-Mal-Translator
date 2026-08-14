"""Validated, serializable pipeline data contracts."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class TextSpan:
    text: str
    start: int
    end: int
    label: str
    confidence: float
    text_side: str = "source"

    def validate(self, container: str) -> None:
        if not (0 <= self.start < self.end <= len(container)):
            raise ValueError(f"Invalid span offsets: {self.start}:{self.end}")
        if container[self.start:self.end] != self.text:
            raise ValueError(f"Span text does not match offsets: {self.text!r}")
        if not 0 <= self.confidence <= 1:
            raise ValueError("Confidence must be between 0 and 1")


@dataclass(slots=True)
class Entity(TextSpan):
    id: str = ""


@dataclass(slots=True)
class Relation:
    id: str
    subject_id: str
    predicate: str
    object_id: str
    confidence: float
    method: str


@dataclass(slots=True)
class TemporalExpression(TextSpan):
    id: str = ""
    normalized: str | None = None


@dataclass(slots=True)
class Event:
    id: str
    trigger: TextSpan
    event_type: str
    participant_ids: list[str]
    temporal_ids: list[str]
    confidence: float
    method: str


@dataclass(slots=True)
class Alignment:
    source_tokens: list[str]
    target_tokens: list[str]
    scores: list[list[float]]
    method: str

    def validate(self) -> None:
        if len(self.scores) != len(self.source_tokens):
            raise ValueError("Alignment row count must match source tokens")
        if any(len(row) != len(self.target_tokens) for row in self.scores):
            raise ValueError("Alignment column count must match target tokens")
        if any(not 0 <= value <= 1 for row in self.scores for value in row):
            raise ValueError("Alignment scores must be between 0 and 1")


@dataclass(slots=True)
class PipelineResult:
    source_text: str
    translated_text: str
    source_language: str
    target_language: str
    alignment: Alignment
    entities: list[Entity] = field(default_factory=list)
    relations: list[Relation] = field(default_factory=list)
    temporal_expressions: list[TemporalExpression] = field(default_factory=list)
    events: list[Event] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)
    model_versions: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    translated_entities: list[Entity] = field(default_factory=list)

    def validate(self) -> None:
        if not self.source_text or not self.translated_text:
            raise ValueError("Source and translated text must be non-empty")
        self.alignment.validate()
        entity_ids = {entity.id for entity in self.entities}
        temporal_ids = {item.id for item in self.temporal_expressions}
        if len(entity_ids) != len(self.entities) or len(temporal_ids) != len(self.temporal_expressions):
            raise ValueError("Entity and temporal IDs must be unique")
        translated_entity_ids = {e.id for e in self.translated_entities}
        if len(translated_entity_ids) != len(self.translated_entities):
            raise ValueError("Translated entity IDs must be unique")
        for entity in self.entities:
            entity.validate(self.source_text if entity.text_side == "source" else self.translated_text)
        for entity in self.translated_entities:
            entity.validate(self.translated_text)
        for item in self.temporal_expressions:
            item.validate(self.source_text if item.text_side == "source" else self.translated_text)
        for relation in self.relations:
            if relation.subject_id not in entity_ids or relation.object_id not in entity_ids:
                raise ValueError("Relation references an unknown entity")
        for event in self.events:
            event.trigger.validate(self.source_text if event.trigger.text_side == "source" else self.translated_text)
            if not set(event.participant_ids) <= entity_ids or not set(event.temporal_ids) <= temporal_ids:
                raise ValueError("Event contains an unresolved reference")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return asdict(self)

