"""Safe entity highlighting helpers for the dashboard."""

from __future__ import annotations

import html

from .schemas import TextSpan

COLORS = {"PERSON": "#fde68a", "LOCATION": "#bfdbfe", "ORGANIZATION": "#bbf7d0", "EVENT_TRIGGER": "#fecaca", "DATE": "#ddd6fe", "RELATIVE_DATE": "#ddd6fe"}


def highlight_html(text: str, spans: list[TextSpan]) -> str:
    cursor = 0
    parts: list[str] = []
    for span in sorted(spans, key=lambda value: value.start):
        if span.start < cursor:
            continue
        parts.append(html.escape(text[cursor:span.start]))
        color = COLORS.get(span.label, "#e5e7eb")
        parts.append(f'<mark style="background:{color};padding:2px 4px;border-radius:4px" title="{html.escape(span.label)}">{html.escape(span.text)}</mark>')
        cursor = span.end
    parts.append(html.escape(text[cursor:]))
    return "".join(parts)

