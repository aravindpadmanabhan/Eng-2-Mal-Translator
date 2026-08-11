from nlpa_a2.schemas import Entity
from nlpa_a2.visualization import highlight_html


def test_highlighter_escapes_user_html():
    text = "<b>Anita</b>"
    entity = Entity("Anita", 3, 8, "PERSON", 0.9, "source", "ent-1")
    rendered = highlight_html(text, [entity])
    assert "&lt;b&gt;" in rendered and "<b>" not in rendered
    assert "<mark" in rendered

