"""spaCy ML-based NER for English text; degrades gracefully when model is absent."""

from __future__ import annotations

from ..schemas import Entity

# Map spaCy entity labels to the assignment schema labels
_LABEL_MAP: dict[str, str] = {
    "PERSON": "PERSON",
    "GPE": "LOCATION",   # geo-political entity (city, country, state)
    "LOC": "LOCATION",
    "FAC": "LOCATION",   # facility (airport, stadium, etc.)
    "ORG": "ORGANIZATION",
}

_nlp = None
_model_checked: bool = False


def _load_nlp():
    global _nlp, _model_checked
    if _model_checked:
        return _nlp
    _model_checked = True
    try:
        import spacy
        _nlp = spacy.load("en_core_web_sm", disable=["parser", "lemmatizer"])
    except Exception:
        _nlp = None  # model not installed; callers fall back to rule-based
    return _nlp


def spacy_available() -> bool:
    """Return True when en_core_web_sm loaded successfully."""
    return _load_nlp() is not None


def spacy_ner(text: str, side: str, id_offset: int = 0) -> list[Entity]:
    """Extract NER entities using spaCy en_core_web_sm.

    Returns an empty list when the model is not installed so callers
    can fall back to the rule-based extractor transparently.
    """
    nlp = _load_nlp()
    if nlp is None:
        return []
    doc = nlp(text)
    result: list[Entity] = []
    for ent in doc.ents:
        schema_label = _LABEL_MAP.get(ent.label_)
        if schema_label is None:
            continue
        result.append(Entity(
            ent.text, ent.start_char, ent.end_char,
            schema_label, 0.88, side,
            f"ent-{id_offset + len(result) + 1}",
        ))
    return result
