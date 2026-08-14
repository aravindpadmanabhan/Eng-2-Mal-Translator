from pathlib import Path

import nlpa_a2.extraction.spacy_ner as _spacy_ner_mod
from streamlit.testing.v1 import AppTest
from nlpa_a2.translation import IndicTrans2Translator
from tests.helpers import FakeTranslator

_APP_PATH = str(Path(__file__).parents[1] / "app.py")


def test_dashboard_runs_and_exposes_core_controls(monkeypatch):
    monkeypatch.setattr(IndicTrans2Translator, "translate", FakeTranslator().translate)
    # Prevent real spaCy model loading; HybridExtractor falls back to rule-based
    monkeypatch.setattr(_spacy_ner_mod, "_model_checked", True)
    monkeypatch.setattr(_spacy_ner_mod, "_nlp", None)
    app = AppTest.from_file(_APP_PATH, default_timeout=30).run()
    assert not app.exception
    assert any("English–Malayalam" in title.value for title in app.title)
    assert len(app.text_area) == 1
    assert any(button.label == "Translate and extract" for button in app.button)
    assert len(app.toggle) == 4
    next(button for button in app.button if button.label == "Translate and extract").click().run()
    assert not app.exception
    assert any(item.value == "Word alignment" for item in app.subheader)
    assert any(item.value == "Named entities" for item in app.subheader)
    assert any(item.value == "Download knowledge base" for item in app.subheader)
