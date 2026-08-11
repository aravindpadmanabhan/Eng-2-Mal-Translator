"""Deterministic test doubles; never used by the production application."""

from nlpa_a2.preprocessing import tokenize
from nlpa_a2.translation import TranslationOutput


class FakeTranslator:
    name = "test-double"

    TRANSLATIONS = {
        ("eng_Latn", "mal_Mlym"): "അനിത കൊച്ചി സന്ദർശിച്ചു ഇന്ന്.",
        ("mal_Mlym", "eng_Latn"): "Anita visited Kochi today.",
    }

    def translate(self, text: str, source: str, target: str) -> TranslationOutput:
        translated = self.TRANSLATIONS[(source, target)]
        source_tokens, target_tokens = tokenize(text), tokenize(translated)
        links = [(i, min(i, len(target_tokens) - 1), 0.8) for i in range(len(source_tokens))]
        return TranslationOutput(
            translated, source_tokens, target_tokens, links,
            model_name=self.name, alignment_method="test-alignment",
        )
