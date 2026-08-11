# Task B — Efficiency and System Optimization Plan

## 1. Pipeline strategies

### Translate then extract

Malayalam is translated into English and mature English NER, relation, and event models process the result. This design provides broad tooling, easier debugging, and a single IE stack for many source languages. Its central weakness is error propagation: mistranslated names, morphology, negation, dates, or event triggers can remove or alter the evidence needed by IE. Translation quality therefore places an upper bound on extraction quality. It also adds translation latency even when only structured information is needed.

### Direct cross-lingual extraction

A multilingual model extracts directly from Malayalam, optionally transferring representations learned from English. It preserves original spans and avoids MT-induced semantic changes. It can reduce stages and latency, but Malayalam-labeled relation/event data are scarce, multilingual performance can be uneven, and failures are harder to isolate. A model advertised as multilingual must be tested specifically on Malayalam.

### Recommended hybrid

Use direct extraction where a validated Malayalam component exists; otherwise use translate-then-extract and retain both original and translated spans with provenance. Compare both routes per task rather than assuming one winner. Fall back gracefully and expose the method/confidence in every record.

## 2. Empirical comparison plan

Create a versioned, manually reviewed bilingual set of at least 300 examples balanced across news, government, health, and technology. Include people, organizations, locations, explicit/relative dates, multiple entities, negation, and Malayalam morphology. Split by document into development and held-out test partitions so near-duplicate sentences cannot leak.

Run translate-then-extract and direct cross-lingual pipelines on identical test items and hardware. Record model revision, preprocessing, decoding parameters, seed, device, batch size, input length, and warm-up policy.

Measure:

- MT: chrF and SacreBLEU; COMET only when its model and license are available.
- NER: strict span/type precision, recall, and F1.
- Relations: entity-pair and predicate micro/macro F1.
- Events/time: trigger F1, normalized-time accuracy, and event–time link F1.
- End to end: knowledge-base slot F1 measured against original-text annotations.
- Systems: cold/warm p50/p95 latency, documents per second, peak resident memory, model size, and failure rate.

Use paired bootstrap confidence intervals for quality deltas. Inspect errors by unknown word, entity type, sentence length, code mixing, morphology, and temporal-expression type. Accept a deployment candidate only if it meets p95 latency and memory limits while its end-to-end F1 loss is within the agreed tolerance.

## 3. Compression experiments

### Quantization

Evaluate FP16/BF16, dynamic INT8, weight-only 8-bit, and 4-bit loading where supported. Calibrate on representative Malayalam text, not English-only samples. Measure all quality and system metrics because aggressive quantization can disproportionately damage rare Malayalam tokens.

### Pruning

Compare structured attention-head/feed-forward pruning with gradual magnitude pruning. Fine-tune after pruning and prefer structured sparsity that produces real wall-clock gains on the target runtime. Reject configurations that reduce parameter count without lowering measured latency or memory.

### Knowledge distillation

Distill a strong English–Malayalam teacher into a smaller student using hard targets, teacher logits, and sequence-level translations. For IE, distill multilingual token/span and relation logits into task-specific students. Mix authentic labeled Malayalam data with carefully filtered synthetic translations and evaluate on authentic held-out text.

## 4. Experiment matrix and deployment architecture

Test baseline, INT8, 4-bit, 20% structured pruning, distilled student, and combined student+INT8 variants. For each, record quality metrics, p50/p95 latency, throughput, peak memory, disk size, and energy proxy when available. A proposed acceptance gate is no more than 2 absolute points of end-to-end F1 loss, at least 30% lower p95 latency, and at least 40% lower memory than the uncompressed model; revise thresholds using product constraints before testing.

Deploy the selected model behind a stateless inference service with lazy loading, process-level caching, bounded input, dynamic batching, request timeouts, health checks, and structured metrics. Cache only privacy-safe normalized requests. Scale replicas on queue latency, keep the Streamlit UI separate from model workers, and use a circuit breaker for unavailable optional models.

## 5. Reproducibility and decision rule

Store configuration, model hashes, dataset version, environment lock file, raw per-example predictions, benchmark JSON, and evaluation scripts. Repeat latency runs and report distributions rather than a single best value. Select the smallest configuration that meets quality, p95 latency, memory, and reliability gates. If no compressed model passes, retain the baseline and optimize batching/caching before accepting an unjustified quality loss.

