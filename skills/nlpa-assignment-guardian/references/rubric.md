# Assignment validation rubric

## Core application

- Accept English and Malayalam; additional Indic languages are optional.
- Select or reliably detect source language and select target language.
- Translate English→Malayalam and Malayalam→English with documented preprocessing and verified model language codes.
- Display source and translation together.
- Display a labeled word-alignment table/heatmap or honestly labeled cross-lingual attention visualization.
- Highlight named entities with a legend.
- Display relations as entity-linked rows or graph edges.
- Display event triggers linked to temporal expressions.
- Independently toggle alignment and IE components.
- Download valid UTF-8 JSON and CSV representations.

## Engineering evidence

- Separate UI, orchestration, translation, extraction, visualization, and export responsibilities.
- Cache heavyweight models and expose model/revision/device provenance.
- Validate offsets, IDs, confidence ranges, and alignment shape.
- Handle empty/long/mixed-script input, Malayalam combining signs and chillu characters, and empty IE results.
- Include deterministic unit/integration tests and opt-in real-model smoke checks.
- Record reproducible latency/memory measurements with hardware and parameters.

## Submission evidence

- Well-documented Python source.
- Setup and local run guide.
- Technical system report covering architecture, preprocessing, tools, challenges, limitations, and evidence.
- At least four ordered screenshots covering input/language selection, translation/alignment, IE, and JSON/CSV downloads; include toggle evidence in these or additional screenshots.
- Standalone Task-B PDF comparing pipeline strategies and proposing compression/scalability experiments.

## Severity

- Blocker: a stated rubric feature is absent, fake, unparsable, structurally invalid, or contradicted by documentation.
- Warning: feature exists but evidence, robustness, accessibility, or reproducibility is incomplete.
- Pass: implementation and direct evidence agree.
