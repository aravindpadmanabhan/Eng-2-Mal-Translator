import pytest

from nlpa_a2.translation import IndicTrans2Translator
from nlpa_a2.translation.ai4bharat import expand_iso_dates


def test_correct_checkpoint_for_each_direction():
    translator = IndicTrans2Translator(local_files_only=True)
    assert translator.model_for("eng_Latn", "mal_Mlym") == "ai4bharat/indictrans2-en-indic-dist-200M"
    assert translator.model_for("mal_Mlym", "eng_Latn") == "ai4bharat/indictrans2-indic-en-dist-200M"
    with pytest.raises(ValueError):
        translator.model_for("eng_Latn", "eng_Latn")


def test_iso_dates_are_expanded_before_indictrans_preprocessing():
    assert expand_iso_dates("on 2025-02-10", "eng_Latn") == "on 10 February 2025"
    assert expand_iso_dates("2025-02-10 ന്", "mal_Mlym") == "2025 ഫെബ്രുവരി 10 ന്"
    assert expand_iso_dates("invalid 2025-99-10", "eng_Latn") == "invalid 2025-99-10"
