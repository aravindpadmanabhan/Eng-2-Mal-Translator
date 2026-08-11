# English–Malayalam Translation and Information Extraction

This assignment implements a local Streamlit dashboard for bidirectional English–Malayalam translation, derived word alignment, named entities, semantic relations, event triggers, temporal expressions, and UTF-8 JSON/CSV export.

## What is implemented

- English (`eng_Latn`) ↔ Malayalam (`mal_Mlym`) neural translation using AI4Bharat IndicTrans2 distilled 200M checkpoints.
- A clearly labelled position/string-similarity alignment heatmap derived from neural output. It is not presented as model attention.
- Bilingual rule-based NER, relation classification, event extraction, and event–time linking with confidence and method provenance.
- Independent visibility toggles and parseable JSON plus a ZIP of relational CSV tables.

AI4Bharat IndicTrans2 is the sole production translation backend. Deterministic unit tests use test doubles, not a user-visible fallback.

## Requirements

- Python 3.11 or newer (validated with Python 3.14.2)
- CPU is supported but slower; CUDA is used automatically when available
- A Hugging Face account with access approved for both gated AI4Bharat checkpoints

## Install and run

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
hf auth login
PYTHONPATH=src python3 scripts/download_models.py
python3 -m streamlit run app.py
```

Before logging in, open and accept the access conditions for both models:

- <https://huggingface.co/ai4bharat/indictrans2-en-indic-dist-200M>
- <https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M>

The first inference downloads the selected checkpoint and can take several minutes. Model files are cached by Hugging Face and the loaded model is cached by Streamlit.

Open the URL shown by Streamlit, normally `http://localhost:8501`.

## Use the dashboard

1. Choose an English or Malayalam example, or enter source text.
2. Select the source language (or auto-detect) and the opposite target language.
3. Choose which alignment/IE components to show and select **Translate and extract**.
4. Inspect translation, alignment, entities, relations, events, and time links.
5. Download the complete JSON or CSV ZIP knowledge base.

## Tests and validation

```bash
python3 -m pip install -r requirements-dev.txt
PYTHONPATH=src python3 -m pytest -q
PYTHONPATH=src python3 scripts/benchmark.py
python3 skills/nlpa-assignment-guardian/scripts/validate_assignment.py --root . --strict
```

The deterministic suite does not use the network. It validates checkpoint selection, Malayalam Unicode handling, both translation directions through test doubles, alignment shape, entity offsets, IE links, safe HTML, exports, and dashboard startup. Run the real-model smoke test after downloading both checkpoints.

```bash
NLPA_RUN_REAL_MODEL_TESTS=1 PYTHONPATH=src python3 -m pytest -m real_model -q
```

The latest complete offline-model run passes all 16 tests, and the strict assignment validator reports 17 passes with no warnings or failures. Re-run these commands on the submission machine rather than treating the recorded result as a substitute for validation.

To regenerate browser evidence, install Chromium once and run the capture script while Streamlit is running:

```bash
python3 -m playwright install chromium
PYTHONPATH=src python3 scripts/capture_screenshots.py
```

## Data and privacy

Inference runs locally. Source text is not persisted or logged by the application. Input is limited to 5,000 characters and HTML is escaped before highlighted output is rendered. Do not commit `.env` files or downloaded model caches.

## Project layout

```text
app.py                     Streamlit dashboard
src/nlpa_a2/               Core pipeline, AI4Bharat adapter, IE, schemas, exports
tests/                     Unit, integration, and app smoke tests
scripts/benchmark.py       Repeatable latency benchmark
scripts/download_models.py Checkpoint access/download check
scripts/capture_screenshots.py Browser evidence and export verification
docs/SYSTEM_REPORT.md      Technical report
docs/TASK_B.md             Task-B source
Task-B.pdf                 Standalone Task-B deliverable
docs/screenshots/          Ordered workflow evidence
skills/nlpa-assignment-guardian/ Reusable rubric validator skill
```
