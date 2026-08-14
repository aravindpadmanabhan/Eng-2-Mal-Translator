"""Lazy local inference adapter for AI4Bharat IndicTrans2 distilled models."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any

from ..preprocessing import tokenize
from .base import TranslationOutput

MODEL_BY_DIRECTION = {
    ("eng_Latn", "mal_Mlym"): "ai4bharat/indictrans2-en-indic-dist-200M",
    ("mal_Mlym", "eng_Latn"): "ai4bharat/indictrans2-indic-en-dist-200M",
}

ISO_DATE_RE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
MALAYALAM_MONTHS = {
    1: "ജനുവരി", 2: "ഫെബ്രുവരി", 3: "മാർച്ച്", 4: "ഏപ്രിൽ",
    5: "മേയ്", 6: "ജൂൺ", 7: "ജൂലൈ", 8: "ഓഗസ്റ്റ്",
    9: "സെപ്റ്റംബർ", 10: "ഒക്ടോബർ", 11: "നവംബർ", 12: "ഡിസംബർ",
}


class ModelUnavailableError(RuntimeError):
    """Raised when dependencies, access approval, or model files are unavailable."""


@dataclass(slots=True)
class _LoadedModel:
    tokenizer: Any
    model: Any
    processor: Any
    torch: Any
    device: str


class IndicTrans2Translator:
    """Translate English/Malayalam using the official AI4Bharat HF checkpoints.

    Models load only on first use. Hugging Face access conditions must be accepted
    for both checkpoints and a token supplied through the normal HF login mechanism.
    """

    name = "AI4Bharat IndicTrans2 distilled 200M"

    def __init__(self, local_files_only: bool = False, num_beams: int = 5, max_length: int = 256) -> None:
        self.local_files_only = local_files_only
        self.num_beams = num_beams
        self.max_length = max_length
        self._loaded: dict[str, _LoadedModel] = {}

    def model_for(self, source: str, target: str) -> str:
        try:
            return MODEL_BY_DIRECTION[(source, target)]
        except KeyError as exc:
            raise ValueError(f"Unsupported IndicTrans2 direction: {source} -> {target}") from exc

    def warm_up(self) -> list[str]:
        """Download/load both required checkpoints and return their identifiers."""
        names = list(dict.fromkeys(MODEL_BY_DIRECTION.values()))
        for name in names:
            self._load(name)
        return names

    def _load(self, model_name: str) -> _LoadedModel:
        if model_name in self._loaded:
            return self._loaded[model_name]
        try:
            import torch
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
            try:
                from IndicTransToolkit import IndicProcessor
            except ImportError:
                from IndicTransToolkit.IndicTransToolkit import IndicProcessor

            device = "cuda" if torch.cuda.is_available() else "cpu"
            def load_components(local_only: bool) -> tuple[Any, Any]:
                tokenizer_value = AutoTokenizer.from_pretrained(
                    model_name, trust_remote_code=True, local_files_only=local_only
                )
                model_value = AutoModelForSeq2SeqLM.from_pretrained(
                    model_name, trust_remote_code=True, local_files_only=local_only
                ).to(device)
                return tokenizer_value, model_value

            if self.local_files_only:
                tokenizer, model = load_components(True)
            else:
                try:
                    # Avoid unnecessary Hub calls after the first successful download.
                    tokenizer, model = load_components(True)
                except OSError:
                    tokenizer, model = load_components(False)
            # Set both persistent flags as well as the per-call flag. This protects
            # Streamlit sessions that retain a model across application reruns.
            model.config.use_cache = False
            if getattr(model, "generation_config", None) is not None:
                model.generation_config.use_cache = False
            model.eval()
            loaded = _LoadedModel(tokenizer, model, IndicProcessor(inference=True), torch, device)
            self._loaded[model_name] = loaded
            return loaded
        except Exception as exc:
            raise ModelUnavailableError(
                f"Could not load {model_name}. Accept both AI4Bharat model access conditions "
                "on Hugging Face, run `hf auth login`, and install requirements-ai4bharat.txt. "
                f"Original error: {type(exc).__name__}: {exc}"
            ) from exc

    def translate(self, text: str, source: str, target: str) -> TranslationOutput:
        model_name = self.model_for(source, target)
        loaded = self._load(model_name)
        model_text = expand_iso_dates(text, source)
        batch = loaded.processor.preprocess_batch(
            [model_text], src_lang=source, tgt_lang=target, visualize=False
        )
        inputs = loaded.tokenizer(
            batch, padding="longest", truncation=True, max_length=self.max_length,
            return_tensors="pt", return_attention_mask=True,
        ).to(loaded.device)
        with loaded.torch.inference_mode():
            generated = loaded.model.generate(
                # The distilled model's custom decoder is incompatible with the
                # current Transformers cache object on CPU; disabling cache keeps
                # beam-search output equivalent while avoiding invalid None entries.
                **inputs, use_cache=False, min_length=0, max_length=self.max_length,
                num_beams=self.num_beams, num_return_sequences=1,
            )
        decoded = loaded.tokenizer.batch_decode(
            generated, skip_special_tokens=True, clean_up_tokenization_spaces=True
        )
        translated = loaded.processor.postprocess_batch(decoded, lang=target)[0]
        source_tokens, target_tokens = tokenize(text), tokenize(translated)
        links, method = _attention_links(loaded, inputs, generated, source_tokens, target_tokens)
        return TranslationOutput(
            translated, source_tokens, target_tokens, links,
            model_name=model_name,
            alignment_method=method,
        )


def _subword_word_groups(tokens: list[str]) -> list[list[int]]:
    """Group SentencePiece subword token indices into word groups via the ▁ word-start marker.

    Skips special tokens, tokens with >> prefix, and IndicProcessor language-direction
    codes like 'eng_Latn'/'mal_Mlym' that appear at the front of every sequence.
    """
    _skip = frozenset(('<s>', '</s>', '<pad>', '<unk>'))
    groups: list[list[int]] = []
    for i, tok in enumerate(tokens):
        if tok in _skip or tok.startswith('>>'):
            continue
        # Skip IndicProcessor language direction tokens: e.g. 'eng_Latn', 'mal_Mlym'
        if '_' in tok and not tok.startswith('▁'):
            continue
        if not groups or tok.startswith('\u2581'):
            groups.append([i])
        else:
            groups[-1].append(i)
    return groups


def _attention_links(
    loaded: _LoadedModel,
    inputs: Any,
    generated: Any,
    source_tokens: list[str],
    target_tokens: list[str],
) -> tuple[list[tuple[int, int, float]], str]:
    """Derive word-level alignment from encoder-decoder cross-attention.

    Runs a teacher-forced forward pass using the beam-search output to extract
    cross-attention weights, then pools from subword to word level. Falls back
    to heuristic alignment on any error.
    """
    import numpy as np
    torch = loaded.torch
    _fallback_method = "position-and-string-similarity (derived; not model attention)"
    try:
        with torch.no_grad():
            out = loaded.model(
                input_ids=inputs["input_ids"],
                attention_mask=inputs["attention_mask"],
                decoder_input_ids=generated,
                output_attentions=True,
                use_cache=False,
            )
        cross_attns = getattr(out, "cross_attentions", None)
        if not cross_attns:
            return _heuristic_links(source_tokens, target_tokens), _fallback_method

        # Stack all decoder layers → (L, 1, H, T, S); average over L and H → (T, S)
        attn = (
            torch.stack(list(cross_attns), dim=0)
            .mean(dim=(0, 2))
            .squeeze(0)
            .cpu()
            .float()
            .numpy()
        )
        T, S = attn.shape

        src_sub = loaded.tokenizer.convert_ids_to_tokens(inputs["input_ids"][0])
        tgt_sub = loaded.tokenizer.convert_ids_to_tokens(generated[0])
        src_groups = _subword_word_groups(src_sub)[:len(source_tokens)]
        tgt_groups = _subword_word_groups(tgt_sub)[:len(target_tokens)]

        if not src_groups or not tgt_groups:
            return _heuristic_links(source_tokens, target_tokens), _fallback_method

        n_src, n_tgt = len(src_groups), len(tgt_groups)
        word_attn = np.zeros((n_tgt, n_src), dtype=np.float32)
        for ti, tg in enumerate(tgt_groups):
            for si, sg in enumerate(src_groups):
                vs = [i for i in tg if i < T]
                vr = [i for i in sg if i < S]
                if vs and vr:
                    word_attn[ti, si] = attn[np.ix_(vs, vr)].mean()

        # Row-normalise so each target word's attention distribution sums to 1
        row_sums = word_attn.sum(axis=1, keepdims=True)
        word_attn /= np.where(row_sums == 0, 1.0, row_sums)

        links: list[tuple[int, int, float]] = []
        for si in range(n_src):
            col = word_attn[:, si]
            if col.max() > 0:
                ti = int(col.argmax())
            else:
                ti = round(si * (n_tgt - 1) / max(1, n_src - 1))
            links.append((si, ti, float(min(col[ti], 1.0))))

        return links, "neural cross-attention (encoder-decoder, averaged over all layers and heads)"
    except Exception:
        return _heuristic_links(source_tokens, target_tokens), _fallback_method


def _heuristic_links(source_tokens: list[str], target_tokens: list[str]) -> list[tuple[int, int, float]]:
    """Provide a clearly-labelled display alignment when attention is unavailable."""
    if not source_tokens or not target_tokens:
        return []
    links: list[tuple[int, int, float]] = []
    for source_index, source_token in enumerate(source_tokens):
        exact = [i for i, token in enumerate(target_tokens) if token.casefold() == source_token.casefold()]
        if exact:
            target_index, score = exact[0], 0.85
        else:
            target_index = round(source_index * (len(target_tokens) - 1) / max(1, len(source_tokens) - 1))
            score = 0.4
        links.append((source_index, target_index, score))
    return links


def expand_iso_dates(text: str, source_language: str) -> str:
    """Prevent IndicProcessor entity placeholders from leaking for ISO dates.

    Only the model input is changed. Pipeline source text and IE character offsets
    continue to use the original normalized string.
    """
    def replace(match: re.Match[str]) -> str:
        try:
            value = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except ValueError:
            return match.group(0)
        if source_language == "eng_Latn":
            return f"{value.day} {value.strftime('%B')} {value.year}"
        if source_language == "mal_Mlym":
            return f"{value.year} {MALAYALAM_MONTHS[value.month]} {value.day}"
        return match.group(0)

    return ISO_DATE_RE.sub(replace, text)
