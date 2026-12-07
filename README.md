# Virelion-CardiBench

CardiBench is the benchmark and dataset-intelligence layer for cardiac machine-learning evaluation in the Virelion HeartTwin stack. It combines leakage-aware benchmark construction with conservative public-evidence discovery, search, and protocol-scoped result history. It defines benchmark manifests, biological grouping rules, leakage checks, and reproducible benchmark artifacts.


<!-- VALIDATION_PRODUCT_STATUS:BEGIN -->
## Validation and product completion status

**Reviewed 2026-10-14; implementation base `b5a1983145bc`.** **Status: Manifest/leakage/admission infrastructure; dataset fitness remains cohort-specific.** This is an evidence-backed scope assessment, not a percentage-complete estimate or a declaration that the product is finished.

| Area | Current evidence / remaining gate |
|---|---|
| Software / operational checks | Automated test sources and CI definitions are present; this documentation audit does not report a new algorithm/data-validation run. |
| Scientific or domain evidence | Candidate discovery and fail-closed admission do not auto-admit data. Schema-valid grouping and materialization are software evidence; biological representativeness depends on reconciled source metadata. |
| Remaining for the declared product scope | Complete cohort-specific subject/sample/condition/time/region reconciliation and raw-source hashes; freeze independent splits and metric policies; audit deduplication/study-family leakage and evidence fitness; qualify source refresh and result-history operations without bypassing manual admission. |

Evidence and limits: [repository report](SCIENTIFIC_AUDIT_2026-10-09.md). The [organization status index](https://github.com/Virelion-Biotech/Virelion-HeartTwin/blob/main/docs/STACK_VALIDATION_STATUS.md) separates software, numerical, data-readiness and empirical qualification. Code/schema execution or a completed download is not a substitute for endpoint-specific validation.
<!-- VALIDATION_PRODUCT_STATUS:END -->

## Therapeutic-product evidence casebook

A new curation-first specification is available at [`benchmarks/therapeutic_products/cardiac_regeneration_casebook.v1.json`](benchmarks/therapeutic_products/cardiac_regeneration_casebook.v1.json). It defines evidence questions and interpretation safeguards for CardiAMP, ProtheraCytes and SGT-501. It intentionally contains no unadjudicated clinical efficacy values. Curators must attach primary sources, analysis populations, endpoint definitions and provenance before scoring.

## Therapeutic evidence adjudication workflow

The [human-review curation protocol](docs/THERAPEUTIC_EVIDENCE_CURATION.md) and [Colab notebook](notebooks/colab/Virelion_Therapeutic_Evidence_Curation.ipynb) prepare a source-hashed workpaper for the existing CardiAMP, ProtheraCytes and SGT-501 casebook entries. The workflow is CPU-only and uses public sources. It requires two independent reviewers and a named adjudicator, preserves `not_reported` values, and never auto-admits records or ranks candidates. A successful workpaper check only permits second-stage manual benchmark review.

## What it contains

- Metadata-first dataset and sample registries.
- Cardiac phenotype and condition normalization.
- Biological subject/donor/animal and technical-replicate grouping.
- Study, species, temporal, cell-context, and region split policies.
- Leakage validation and benchmark-readiness checks.
- Deterministic benchmark manifests and materialized assignments.
- Provenance hashes and reproducible benchmark artifacts.
- Benchmark definitions for cardiac-state, injury, transfer, temporal, multimodal, and challenge evaluation.
- CLI validation and repository audit commands.

CardiBench does not redistribute source datasets.

## Installation

```bash
pip install -e '.[test]'
pytest -q
```

## Usage

```bash
cardibench validate-manifest benchmarks/manifests/mi-vs-reference.v1.json
cardibench validate-all-manifests
cardibench list-benchmarks --json
cardibench audit --strict .
```

## Inputs and outputs

**Inputs:** dataset/sample metadata, benchmark manifests, biological grouping metadata, split policies, and benchmark definitions.

**Outputs:** validated benchmark manifests, deterministic split assignments, materialized benchmark artifacts, provenance hashes, readiness/audit reports, and benchmark metadata.

Preferred split hierarchy is biological subject, donor/animal, study for study-held-out tasks, and other required biological contexts. Technical replicates must not cross partitions.

## Validation

Validation checks schema and manifest integrity, grouping rules, leakage, duplicate or incompatible assignments, and benchmark readiness. Materialized benchmarks record benchmark identity, policy, seed, metadata, and a canonical SHA-256 digest.

Passing benchmark validation does not establish that a dataset is biologically representative or clinically generalizable.

## Limitations

Benchmark quality depends on the completeness and correctness of source metadata. Sample-level splitting may be unavoidable when stronger grouping metadata are unavailable and can overestimate generalization. Benchmark construction cannot remove biological confounding or study-specific bias.

## License

GNU Affero General Public License v3.0 or later (AGPL-3.0-or-later). See `LICENSE`.


## Living intelligence and HeartTwin integration

CardiBench now exposes `benchmark.health`, `benchmark.search`, `benchmark.catalog`, `benchmark.discover`, `benchmark.result.record`, and `benchmark.results` alongside `benchmark.resolve`. Discovery observations are candidates only: they do not bypass dataset admission, reconciliation, biological grouping, readiness, or leakage checks. HeartTwin remains the orchestrator; CardiBridge owns transport; CardiTrace owns lineage; CardiEval owns independent scoring; CardiAtlas owns biomedical knowledge context.

The intended loop is `discover → reconcile/admit → benchmark.resolve → CardiLearn → CardiEval → benchmark.result.record → CardiTrace`. Search rankings are lexical retrieval signals, never quality or clinical-validity scores. See `docs/INTELLIGENCE_ARCHITECTURE.md`.


## Intelligence release, dashboard, and agent surface

The living intelligence layer can emit a deterministic release descriptor and a dependency-free read-only dashboard from the same catalog/result stores:

```bash
cardibench intelligence-report --json
cardibench release-intelligence
cardibench build-dashboard
```

The repository also includes `skills/cardibench-intelligence/SKILL.md` for HeartTwin-native agent use. It deliberately routes agents through HeartTwin's `benchmark.*` capabilities rather than turning CardiBench or CardiAgent into a second orchestrator.


## Fail-closed candidate admission

`benchmark.admission.assess` and `cardibench assess-admission` validate whether candidate metadata are sufficient for a leakage-checked materialization preview. The assessment never auto-admits a dataset: `ready_for_review` means only that required metadata are explicit and the preview satisfies software gates. Missing biological grouping or policy-specific metadata blocks admission rather than being inferred.


## CardiEval software-reference history

The repository maintains one evaluator-generated software-reference result to continuously verify the CardiBench → CardiEval → result-history path. It uses evaluator-controlled synthetic labels and a label-independent deterministic hash baseline. It is explicitly **not biological, preclinical, or clinical performance** and must not be used to compare scientific models.

## CardiAtlas therapeutic-product evidence ingestion

Export or use the curated CardiAtlas JSONL bundle containing the product records and
their linked evidence records. Then resolve the casebook's references offline:

```bash
cardibench ingest-therapeutic-evidence \
  --casebook benchmarks/therapeutic_products/cardiac_regeneration_casebook.v1.json \
  --atlas-bundle ../Virelion-CardiAtlas/data/therapeutic_products/curated_evidence.v1.jsonl \
  --output build/therapeutic_products/ingested_casebook.v1.json
```

The importer fails closed on missing product/evidence IDs, duplicate record IDs,
product-name mismatches, unlinked evidence, or missing source identifiers/citations/URLs.
It preserves the original source records and casebook interpretation guardrails. It
does not fetch remote data or infer clinical outcomes from free text.


## Cardiac therapeutics evidence benchmark v1

A separate study-level, curation-first registry is available at `benchmarks/therapeutic_evidence/cardiac_therapeutics.v1.json`. It keeps myocardial regeneration, myocardial repair/preservation, genetic disease modification, and vascular tissue engineering in separate strata. Candidate arms are leads only and are not admitted evidence.

Validate and inspect the descriptive stratum counts:

```bash
cardibench validate-therapeutic-benchmark benchmarks/therapeutic_evidence/cardiac_therapeutics.v1.json
cardibench therapeutic-benchmark-summary benchmarks/therapeutic_evidence/cardiac_therapeutics.v1.json
```

Admission requires manual primary-source adjudication, source identifier/URL and a curator-supplied SHA-256 of the captured source artifact, explicit denominator, comparator, endpoint definition, study-family identity, uncertainty, adverse-event ascertainment and risk-of-bias/design fields. No cross-stratum/species/model pooling or modality winner is produced. See [the benchmark protocol](docs/THERAPEUTIC_EVIDENCE_BENCHMARK.md).
