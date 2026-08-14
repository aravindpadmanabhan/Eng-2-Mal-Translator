import csv
import io
import json
import zipfile

from nlpa_a2.export import to_csv_zip, to_json
from nlpa_a2.pipeline import NLPipeline
from tests.helpers import FakeTranslator


def fixture_result():
    return NLPipeline(FakeTranslator()).process("Anita visited Kochi today.", "eng_Latn", "mal_Mlym")


def test_json_is_parseable_utf8():
    payload = to_json(fixture_result())
    data = json.loads(payload.decode("utf-8"))
    assert "അനിത" in data["translated_text"]
    assert data["entities"][0]["text"] == "Anita"


def test_csv_zip_contains_parseable_linked_tables():
    payload = to_csv_zip(fixture_result())
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        assert set(archive.namelist()) == {"entities.csv", "relations.csv", "temporal_expressions.csv", "events.csv", "translated_entities.csv", "translation.csv"}
        rows = list(csv.DictReader(io.StringIO(archive.read("translation.csv").decode("utf-8"))))
        assert "അനിത" in rows[0]["translated_text"]
