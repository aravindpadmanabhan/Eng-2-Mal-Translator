import os

import pytest

from nlpa_a2.translation import IndicTrans2Translator


pytestmark = [
    pytest.mark.real_model,
    pytest.mark.skipif(
        os.getenv("NLPA_RUN_REAL_MODEL_TESTS") != "1",
        reason="Set NLPA_RUN_REAL_MODEL_TESTS=1 after accepting both AI4Bharat model agreements",
    ),
]


@pytest.mark.parametrize(
    "text,source,target",
    [
        ("Anita visited Kochi and launched a health project.", "eng_Latn", "mal_Mlym"),
        ("അനിത കൊച്ചി സന്ദർശിച്ച് ഒരു ആരോഗ്യ പദ്ധതി ആരംഭിച്ചു.", "mal_Mlym", "eng_Latn"),
    ],
)
def test_real_ai4bharat_translation(text, source, target):
    output = IndicTrans2Translator().translate(text, source, target)
    assert output.text.strip()
    assert output.model_name.startswith("ai4bharat/indictrans2-")
    assert output.source_tokens and output.target_tokens

