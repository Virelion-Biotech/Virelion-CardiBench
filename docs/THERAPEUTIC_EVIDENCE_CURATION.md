# Therapeutic evidence curation workflow

## Purpose and scope

The cardiac regeneration casebook currently defines three product-centred cases:

- CardiAMP Cell Therapy System
- ProtheraCytes
- SGT-501

CardiAtlas contains linked product metadata and seven source-evidence records referenced by these cases. These are source leads and structured summaries. Their presence in the JSONL bundle does **not** mean that each clinical claim has been independently source-adjudicated or that any product has been admitted to the comparative therapeutic benchmark.

This workflow builds a human-review queue. It does not rank candidates, impute missing values, infer efficacy, or automatically approve a source.

## Colab-first execution

Open `notebooks/colab/Virelion_Therapeutic_Evidence_Curation.ipynb` in Google Colab. The notebook:

1. Checks out the public CardiBench and CardiAtlas repositories and records their commit SHAs.
2. Resolves every casebook product/evidence reference against the CardiAtlas JSONL bundle.
3. Creates `therapeutic_evidence_adjudication.csv`, `source_inventory.json` and a preparation report.
4. Retrieves the linked public source URLs within a 25 MiB per-source limit, where accessible, and stores unchanged snapshots in the Colab runtime with SHA-256 receipts.
5. Adds snapshot paths and hashes to the workpaper and runs the fail-closed workpaper validator.
6. Exports stage-specific and final ZIP bundles containing the inputs, workpapers, retrieval receipts, code and run metadata. Raw source snapshots are excluded from shared ZIPs by default; they remain in the active Colab runtime for review. Public accessibility is not a redistribution licence.

The notebook is CPU-only. It does not require private patient datasets or a GPU. Source access may be rate-limited or blocked; failures are recorded and must be resolved rather than silently bypassed.

## Local CLI

From the CardiBench repository root:

```bash
python scripts/prepare_therapeutic_curation.py \
  --casebook benchmarks/therapeutic_products/cardiac_regeneration_casebook.v1.json \
  --atlas-bundle /path/to/curated_evidence.v1.jsonl \
  --output-dir outputs/therapeutic_curation
```

After source retrieval and two-person review, validate the completed workpaper:

```bash
python scripts/prepare_therapeutic_curation.py \
  --casebook benchmarks/therapeutic_products/cardiac_regeneration_casebook.v1.json \
  --atlas-bundle /path/to/curated_evidence.v1.jsonl \
  --output-dir outputs/therapeutic_curation \
  --validate-adjudications
```

The validator checks that the source snapshot exists and its bytes match the supplied SHA-256, an exact locator and quotation are recorded, two distinct reviewers have recorded decisions, an adjudicator has documented the outcome, the endpoint/design fields are populated, and a risk-of-bias assessment or explicit rationale is supplied.

A successful workpaper validation is only eligibility for a **second-stage manual benchmark review**. The code deliberately returns `ready_for_benchmark_admission: false`. It does not generate or admit therapeutic benchmark records.

## Source access and reuse

The linked source set contains different rights states. PubMed records show that PMID 29803986 (CardiAMP-HF design) is not open access and has no PMC full text; PMID 41774093 (ProtheraCytes HRQoL, 2026) is under exclusive Springer licence and has no PMC full text; PMID 37952030 (ProtheraCytes potency assay) is available through PMC under CC BY 4.0, subject to attribution and third-party-material exclusions. Trial registry records, SEC filings and company presentations have their own source-specific conditions.

The notebook therefore never assumes that a public URL is permission to redistribute the file. Raw snapshots are kept in the current Colab runtime for source checking and are excluded from the shared ZIP. The ZIP retains URLs, retrieval receipts, source hashes, source locators and workpaper fields so each reviewer can retrieve the source independently. Share a raw source only after checking its actual licence and the rights in any third-party figures/tables.

## Required human review

For every evidence source:

- Confirm that the source identity, publication or registry record, version and date are correct.
- Record an exact page, section, table, figure, supplement or registry-field locator and a short supporting quotation.
- Record study ID and study-family ID; do not conflate multiple publications from the same trial with independent studies.
- Record the biological unit and the unit for each denominator. State the analysis population (for example intention-to-treat, per-protocol, safety or complete-case).
- Preserve endpoint hierarchy: primary, secondary, exploratory and post-hoc outcomes remain separate.
- Record comparator, dose, route, timing, follow-up, effect estimate, units, uncertainty, multiplicity handling, missing data and adverse events.
- Complete a suitable risk-of-bias assessment. A source that does not contain enough information must be marked not assessable with a reason, not assigned a favourable score.
- Two independent reviewers must use distinct reviewer IDs. Disagreement must be visible and resolved by a named adjudicator with a rationale.

Use `not_reported`, `not_assessed` and `not_applicable` deliberately. None is equivalent to zero. A sponsor presentation, company filing, registry entry, abstract and peer-reviewed full report must retain their source class and evidentiary limitations.

## Case-specific guardrails

### CardiAMP

The casebook separates trial design from the sponsor-reported trial outcome. The sponsor presentation reports that the primary efficacy composite was not met and separately describes a favourable biomarker subgroup observation. Do not present the subgroup observation as overall trial success or infer effect modification without the appropriate interaction and multiplicity evidence.

### ProtheraCytes

Keep potency-assay development, trial-design/manufacturing information and the HRQoL subset analysis separate. A within-group HRQoL change is not itself a between-group treatment effect and does not establish the primary major-adverse-cardiac-event endpoint. Preserve the enrolled, per-protocol and complete-case denominators separately.

### SGT-501

Keep the ClinicalTrials.gov registry record separate from the sponsor SEC filing. A planned or anticipated first participant dose is not confirmation that dosing occurred. Phase 1b safety/tolerability evaluation is not human efficacy evidence, and trial authorization/designations are not marketing authorization.

## Admission policy

No record enters a comparative therapeutic benchmark until:

1. Primary-source identity and exact source location have been verified.
2. Two independent reviews and adjudication are complete.
3. Biological unit, denominator, study family, comparator and model system are explicit or explicitly not reported with a rationale.
4. Endpoint definition, population, timepoint, effect and uncertainty are captured without changing endpoint hierarchy.
5. Risk of bias and missingness are assessed.
6. Cross-species, cross-model and cross-stratum pooling are prevented unless a separately justified design is reviewed.
7. A second-stage reviewer confirms that the proposed record fits the declared benchmark question.

Passing a software schema or a workpaper validator is not a scientific endorsement, therapeutic efficacy result, clinical readiness assessment or regulatory determination.
