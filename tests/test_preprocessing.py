import pytest

from nlpa_a2.preprocessing import detect_language, normalize_text, tokenize


def test_detects_malayalam_and_english():
    assert detect_language("അനിത കൊച്ചി സന്ദർശിച്ചു") == "mal_Mlym"
    assert detect_language("Anita visited Kochi") == "eng_Latn"


def test_normalization_preserves_chillu_and_combining_text():
    text = "  കേരളം   നല്ലതാണ്  "
    normalized = normalize_text(text)
    assert normalized == "കേരളം നല്ലതാണ്"
    assert "ർ" in normalize_text("കർമ്മം")


def test_tokenization_retains_malayalam_words():
    assert tokenize("അനിത കൊച്ചി സന്ദർശിച്ചു.") == ["അനിത", "കൊച്ചി", "സന്ദർശിച്ചു", "."]


def test_rejects_empty_input():
    with pytest.raises(ValueError, match="non-empty"):
        normalize_text("   ")

