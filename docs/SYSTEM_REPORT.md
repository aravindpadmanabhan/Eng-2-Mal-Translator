# System Report: Cross-Lingual Information Extraction and MT

## Scope

The system supports English (`eng_Latn`) and Malayalam (`mal_Mlym`) in both translation directions. A Streamlit dashboard integrates AI4Bharat translation, derived word alignment, named entities, relations, events, time expressions, toggles, and JSON/CSV downloads.

## Architecture

The UI calls `NLPipeline`, which normalizes and detects language, invokes a replaceable translator, constructs alignment, runs IE, validates a canonical result, and passes it to visualization/export components. Heavy resources are created once with `st.cache_resource`. Python dataclasses enforce offsets, confidence ranges, matrix dimensions, unique IDs, and foreign-key integrity.

## Translation and preprocessing

The primary translation backend uses AI4Bharat's distilled IndicTrans2 checkpoints: `ai4bharat/indictrans2-en-indic-dist-200M` for English→Malayalam and `ai4bharat/indictrans2-indic-en-dist-200M` for Malayalam→English. It calls the official `IndicProcessor` preprocessing and postprocessing stages, uses beam search, selects CUDA when available, and lazily caches each direction. The model repositories are gated; users must accept both access conditions and authenticate with Hugging Face.

IndicTrans2 is the only production translation backend. Deterministic tests use isolated test doubles so application behavior never silently degrades to a different translator.

Input is normalized with Unicode NFC, repeated horizontal whitespace is collapsed, and original displayed content remains compatible with verified offsets. Malayalam detection uses the U+0D00–U+0D7F range. Tests cover Malayalam words, combining characters, chillu characters, punctuation, empty input, and mixed direction usage.

## Alignment

The heatmap is a derived position/string-similarity alignment because stable word-level attention is not exposed by the normal generation path. It is explicitly labelled as derived alignment—not cross-attention. Matrix dimensions are validated against displayed tokens, and an accessible table is available.

## Information extraction

The explainable bilingual baseline uses curated term patterns for PERSON, LOCATION, and ORGANIZATION entities. Relation triggers classify predicates such as `VISITED`, `MET_WITH`, `SIGNED_WITH`, and `LAUNCHED`; nearest compatible entities become endpoints. Event triggers produce typed events and attach nearest participants and temporal expressions. Dates and relative terms such as “today,” “ഇന്ന്,” and “നാളെ” are normalized where possible. Every record includes confidence or method provenance.

## Interface and export

Users enter text, select source/target language, and independently toggle alignment, entities, relations, and events/time. Results show source and translation side by side. JSON preserves the full nested schema. The CSV download is a ZIP of translation, entity, relation, temporal, and event tables linked by stable IDs.

## Validation and measured performance

Both distilled IndicTrans2 checkpoints and both real translation directions have been smoke-tested locally. On macOS 26.5.2 ARM64 with Python 3.14.2, six paired warm core-pipeline runs measured mean 491.262 ms, median 491.739 ms, and p95 687.8 ms. Initial load plus inference measured 2453.466 ms for English→Malayalam and 580.842 ms for Malayalam→English; these figures exclude Streamlit rendering. Deterministic tests validate model IDs, date preprocessing, pipeline invariants, IE integrity, UTF-8 exports, safe rendering, and app startup.

## Challenges and limitations

- IndicTrans2 requires gated Hugging Face access, a large first download, and substantial CPU latency and memory.
- Rule-based IE has limited entity and predicate coverage and is sensitive to phrasing.
- Relative date normalization depends on execution date.
- Lexical scores are not neural attention and should not be interpreted as model explanations.
- Quality metrics require a separately labeled Malayalam evaluation set; this submission does not invent BLEU or IE F1 values.

The architecture keeps AI4Bharat inference inspectable and fails clearly when a checkpoint is unavailable. Task B defines how to compare and compress production-grade alternatives.

## Reproducibility and submission artifacts

Production dependencies are pinned or bounded in `requirements.txt`; test and evidence-generation tools are isolated in `requirements-dev.txt`. `docs/benchmark.json` contains the machine-readable measurements summarized above. Four ordered screenshots demonstrate input and language selection, translation with alignment, extraction, and both download controls. `Task-B.pdf` is generated from `docs/TASK_B.md`. Local environments, credentials, model caches, generated downloads, Python caches, and PDF render intermediates are deliberately excluded from the submission.

## Attribution

IndicTrans2: Gala, Chitale, Raghavan, Gumma, Doddapaneni et al., “IndicTrans2: Towards High-Quality and Accessible Machine Translation Models for all 22 Scheduled Indian Languages,” Transactions on Machine Learning Research, 2023. Model and usage documentation: <https://github.com/AI4Bharat/IndicTrans2>.
