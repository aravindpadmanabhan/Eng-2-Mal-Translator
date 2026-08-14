"""UTF-8 JSON and relational CSV-ZIP exports."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from dataclasses import asdict

from .schemas import PipelineResult


def to_json(result: PipelineResult) -> bytes:
    return json.dumps(result.to_dict(), ensure_ascii=False, indent=2).encode("utf-8")


def to_csv_zip(result: PipelineResult) -> bytes:
    result.validate()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        tables = {
            "entities.csv": [asdict(item) for item in result.entities],
            "relations.csv": [asdict(item) for item in result.relations],
            "temporal_expressions.csv": [asdict(item) for item in result.temporal_expressions],
            "events.csv": [{**asdict(item), "trigger": json.dumps(asdict(item.trigger), ensure_ascii=False), "participant_ids": "|".join(item.participant_ids), "temporal_ids": "|".join(item.temporal_ids)} for item in result.events],
            "translated_entities.csv": [asdict(item) for item in result.translated_entities],
            "translation.csv": [{"source_language": result.source_language, "target_language": result.target_language, "source_text": result.source_text, "translated_text": result.translated_text}],
        }
        for filename, rows in tables.items():
            stream = io.StringIO()
            fields = list(rows[0]) if rows else ["id"]
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
            archive.writestr(filename, stream.getvalue().encode("utf-8"))
    return output.getvalue()

