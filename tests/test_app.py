from streamlit.testing.v1 import AppTest
from nlpa_a2.translation import IndicTrans2Translator
from tests.helpers import FakeTranslator


def test_dashboard_runs_and_exposes_core_controls(monkeypatch):
    monkeypatch.setattr(IndicTrans2Translator, "translate", FakeTranslator().translate)
    app = AppTest.from_file("app.py", default_timeout=15).run()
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
