#!/usr/bin/env python3
"""Fast offline structural validator for the NLPA assignment repository."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path


CORE_PATTERNS = {
    "web entry point": ("app.py", "streamlit_app.py", "src/**/app.py"),
    "dependency manifest": ("requirements.txt", "pyproject.toml", "environment.yml"),
    "setup guide": ("README.md", "SETUP.md", "docs/SETUP.md"),
    "tests": ("tests/test_*.py", "tests/**/test_*.py"),
}


def find_any(root: Path, patterns: tuple[str, ...]) -> list[Path]:
    found: list[Path] = []
    for pattern in patterns:
        found.extend(path for path in root.glob(pattern) if path.is_file())
    return sorted(set(found))


def text_files(root: Path) -> list[Path]:
    suffixes = {".py", ".md", ".toml", ".txt", ".yaml", ".yml"}
    ignored = {".git", ".venv", "venv", "node_modules", "__pycache__"}
    return [
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in suffixes and not ignored.intersection(p.parts)
    ]


def pdf_readable(path: Path) -> bool:
    try:
        return path.stat().st_size > 100 and path.read_bytes()[:5] == b"%PDF-"
    except OSError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--strict", action="store_true", help="Promote warnings to failures.")
    args = parser.parse_args()
    root = args.root.resolve()
    failures: list[str] = []
    warnings: list[str] = []
    passes: list[str] = []

    for label, patterns in CORE_PATTERNS.items():
        matches = find_any(root, patterns)
        (passes if matches else failures).append(
            f"{label}: {', '.join(str(p.relative_to(root)) for p in matches[:3])}" if matches
            else f"missing {label} ({', '.join(patterns)})"
        )

    report = find_any(root, ("docs/*REPORT*.md", "docs/*report*.md", "*REPORT*.md"))
    screenshots = find_any(root, ("docs/screenshots/*.png", "docs/screenshots/*.jpg", "screenshots/*.png"))
    task_b_sources = find_any(root, ("docs/*TASK*B*.md", "docs/*Task*B*.md", "*TASK*B*.md"))
    pdfs = [p for p in find_any(root, ("docs/*.pdf", "*.pdf")) if "task" in p.name.lower() or "part" in p.name.lower()]
    readable_pdfs = [p for p in pdfs if pdf_readable(p)]

    for label, matches in (("system report", report), ("Task-B source", task_b_sources)):
        (passes if matches else warnings).append(
            f"{label}: {matches[0].relative_to(root)}" if matches else f"missing {label}"
        )
    (passes if readable_pdfs else warnings).append(
        f"Task-B PDF: {readable_pdfs[0].relative_to(root)}" if readable_pdfs else "missing or unreadable Task-B PDF"
    )
    if len(screenshots) >= 4:
        passes.append(f"screenshots: {len(screenshots)} file(s)")
    elif screenshots:
        warnings.append(f"only {len(screenshots)} workflow screenshot(s); expected at least 4")
    else:
        warnings.append("missing workflow screenshots")

    files = text_files(root)
    implementation_files = [
        p for p in files
        if p.suffix == ".py" and "skills/nlpa-assignment-guardian" not in p.as_posix()
    ]
    combined = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore") for p in implementation_files
    )
    capability_terms = {
        "translation implementation evidence": r"translate|translation|indictrans|transformers",
        "NER implementation evidence": r"named.?entit|\bNER\b|entity",
        "relation implementation evidence": r"relation",
        "event/time implementation evidence": r"temporal|event|dateparser|dateparser",
        "alignment implementation evidence": r"alignment|attention|heatmap",
        "JSON/CSV export evidence": r"json.*csv|csv.*json|download_button|to_csv",
        "AI4Bharat English-to-Malayalam checkpoint": r"ai4bharat/indictrans2-en-indic-dist-200M",
        "AI4Bharat Malayalam-to-English checkpoint": r"ai4bharat/indictrans2-indic-en-dist-200M",
        "English/Malayalam language codes": r"eng_Latn[\s\S]*mal_Mlym|mal_Mlym[\s\S]*eng_Latn",
    }
    for label, pattern in capability_terms.items():
        if re.search(pattern, combined, re.IGNORECASE | re.DOTALL):
            passes.append(label)
        else:
            failures.append(f"missing {label}")

    todo_hits: list[str] = []
    secret_hits: list[str] = []
    for path in files:
        if path.suffix != ".py" or "skills/nlpa-assignment-guardian" in path.as_posix():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"\b(TODO|FIXME|HACK)\b", text):
            todo_hits.append(str(path.relative_to(root)))
        if re.search(r"(?i)(api[_-]?key|secret|token)\s*=\s*['\"][^'\"]{8,}['\"]", text):
            secret_hits.append(str(path.relative_to(root)))
    if todo_hits:
        warnings.append("TODO/FIXME markers: " + ", ".join(todo_hits[:8]))
    if secret_hits:
        failures.append("possible committed secrets: " + ", ".join(secret_hits[:8]))

    export_candidates = find_any(root, ("outputs/*.json", "exports/*.json", "*.json"))
    for path in export_candidates:
        if path.name in {"package.json", "plugin.json"}:
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            failures.append(f"invalid JSON {path.relative_to(root)}: {exc}")

    for path in root.rglob("*.zip"):
        if not any(part in {"outputs", "exports"} for part in path.parts):
            continue
        if not zipfile.is_zipfile(path):
            failures.append(f"invalid export ZIP: {path.relative_to(root)}")

    if args.strict and warnings:
        failures.extend(f"strict: {message}" for message in warnings)

    print(f"NLPA assignment audit: {root}")
    for message in passes:
        print(f"PASS  {message}")
    for message in warnings:
        print(f"WARN  {message}")
    for message in failures:
        print(f"FAIL  {message}")
    print(f"Summary: {len(passes)} pass, {len(warnings)} warning, {len(failures)} failure")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
