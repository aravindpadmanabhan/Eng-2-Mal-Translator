"""End-to-end orchestration with validation and timing."""

from __future__ import annotations

from time import perf_counter

from .extraction import HybridExtractor, RuleBasedExtractor
from .preprocessing import detect_language, normalize_text
from .schemas import Entity, PipelineResult
from .translation import IndicTrans2Translator, Translator
from .translation.alignment import build_alignment


class NLPipeline:
    def __init__(self, translator: Translator | None = None, extractor: RuleBasedExtractor | None = None) -> None:
        self.translator = translator or IndicTrans2Translator()
        self.extractor = extractor or HybridExtractor()

    def process(self, text: str, source_language: str = "auto", target_language: str | None = None) -> PipelineResult:
        total_start = perf_counter()
        normalized = normalize_text(text)
        source = detect_language(normalized) if source_language == "auto" else source_language
        target = target_language or ("mal_Mlym" if source == "eng_Latn" else "eng_Latn")
        if source == target:
            raise ValueError("Source and target languages must differ")
        mt_start = perf_counter()
        output = self.translator.translate(normalized, source, target)
        mt_ms = (perf_counter() - mt_start) * 1000
        ie_start = perf_counter()
        entities, relations, times, events = self.extractor.extract(normalized, "source")
        # Also run NER on the translated output for cross-lingual extraction display
        trans_ents_raw, _, _, _ = self.extractor.extract(output.text, "translated")
        translated_entities = [
            Entity(e.text, e.start, e.end, e.label, e.confidence, "translated", f"tent-{i + 1}")
            for i, e in enumerate(trans_ents_raw)
        ]
        ie_ms = (perf_counter() - ie_start) * 1000
        warnings = list(output.warnings)
        if output.unknown_tokens:
            warnings.append("Untranslated out-of-vocabulary tokens were preserved: " + ", ".join(output.unknown_tokens[:8]))
        result = PipelineResult(
            normalized, output.text, source, target, build_alignment(output), entities, relations, times, events,
            {"translation": round(mt_ms, 3), "information_extraction": round(ie_ms, 3), "total": round((perf_counter()-total_start)*1000, 3)},
            {"translation": output.model_name, "information_extraction": self.extractor.name}, warnings,
            translated_entities=translated_entities,
        )
        result.validate()
        return result
