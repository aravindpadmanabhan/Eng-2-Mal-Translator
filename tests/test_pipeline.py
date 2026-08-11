import pytest

from nlpa_a2.pipeline import NLPipeline
from tests.helpers import FakeTranslator

ENGLISH = "Anita visited Kochi on 2025-02-10 and launched a new health project."
MALAYALAM = "അനിത 2025-02-10 ന് കൊച്ചി സന്ദർശിച്ചു ഒപ്പം പുതിയ ആരോഗ്യ പദ്ധതി ആരംഭിച്ചു."


@pytest.mark.parametrize(
    "text,source,target,expected",
    [(ENGLISH, "eng_Latn", "mal_Mlym", "അനിത"), (MALAYALAM, "mal_Mlym", "eng_Latn", "Anita")],
)
def test_both_translation_directions(text, source, target, expected):
    result = NLPipeline(FakeTranslator()).process(text, source, target)
    assert expected.casefold() in result.translated_text.casefold()
    assert len(result.alignment.scores) == len(result.alignment.source_tokens)
    assert all(len(row) == len(result.alignment.target_tokens) for row in result.alignment.scores)
    result.validate()


def test_ie_links_resolve_and_time_is_linked():
    result = NLPipeline(FakeTranslator()).process(ENGLISH, "eng_Latn", "mal_Mlym")
    entity_ids = {entity.id for entity in result.entities}
    time_ids = {item.id for item in result.temporal_expressions}
    assert {entity.label for entity in result.entities} >= {"PERSON", "LOCATION"}
    assert result.relations and result.events and result.temporal_expressions
    assert all(relation.subject_id in entity_ids and relation.object_id in entity_ids for relation in result.relations)
    assert any(event.temporal_ids for event in result.events)
    assert all(set(event.temporal_ids) <= time_ids for event in result.events)


def test_auto_detection_and_same_language_rejection():
    assert NLPipeline(FakeTranslator()).process(MALAYALAM, "auto", "eng_Latn").source_language == "mal_Mlym"
    with pytest.raises(ValueError, match="must differ"):
        NLPipeline(FakeTranslator()).process(ENGLISH, "eng_Latn", "eng_Latn")
