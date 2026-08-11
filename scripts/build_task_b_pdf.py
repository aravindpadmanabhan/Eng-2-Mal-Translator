#!/usr/bin/env python3
"""Generate the standalone Task-B PDF from its Markdown source."""

from __future__ import annotations

import re
from pathlib import Path

from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

ROOT = Path(__file__).parents[1]


def footer(canvas, document):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"Task B · Page {document.page}")
    canvas.restoreState()


def main() -> None:
    source = (ROOT / "docs" / "TASK_B.md").read_text(encoding="utf-8")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CenteredTitle", parent=styles["Title"], alignment=TA_CENTER, spaceAfter=14))
    styles.add(ParagraphStyle(name="CompactBody", parent=styles["BodyText"], fontSize=9.5, leading=11.5, spaceAfter=3))
    document = SimpleDocTemplate(str(ROOT / "Task-B.pdf"), pagesize=A4, rightMargin=22*mm, leftMargin=22*mm, topMargin=20*mm, bottomMargin=20*mm, title="Task B — Efficiency and System Optimization Plan")
    story = []
    for raw in source.splitlines():
        line = raw.strip()
        if not line:
            story.append(Spacer(1, 4))
        elif line.startswith("# "):
            story.append(Paragraph(line[2:], styles["CenteredTitle"]))
        elif line.startswith("## "):
            story.append(Paragraph(line[3:], styles["Heading1"]))
        elif line.startswith("### "):
            story.append(Paragraph(line[4:], styles["Heading2"]))
        elif line.startswith("- "):
            story.append(Paragraph("• " + line[2:], styles["CompactBody"]))
        else:
            safe = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
            story.append(Paragraph(safe, styles["CompactBody"]))
    document.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    main()
