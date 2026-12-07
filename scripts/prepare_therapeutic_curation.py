#!/usr/bin/env python3
"""Prepare, but never auto-admit, primary-source therapeutic evidence workpapers.

The output is an auditable human-curation queue. It deliberately preserves
unknown/not-reported values and does not infer endpoints, denominators, effects,
risk of bias, study families, or clinical readiness.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

WORKPAPER_FIELDS = [
    "case_id", "product_id", "product_name", "product_modality",
    "indication_context", "evidence_id", "evidence_name", "source_type",
    "source_identifier", "citation", "source_url", "claimed_year",
    "claimed_evidence_level", "claimed_polarity", "claimed_extracted_claim",
    "source_as_of_date", "source_snapshot_path", "source_file_sha256",
    "source_locator_type", "source_locator", "source_quote",
    "reviewer_1_id", "reviewer_1_decision", "reviewer_1_notes",
    "reviewer_2_id", "reviewer_2_decision", "reviewer_2_notes",
    "adjudicator_id", "adjudication_decision", "adjudication_rationale",
    "study_id", "study_family_id", "species", "model_system",
    "biological_unit", "n_total", "n_per_arm", "analysis_population",
    "intervention", "comparator", "dose_route_timing", "endpoint_role",
    "endpoint_name", "endpoint_definition", "endpoint_timepoint",
    "effect_estimate", "effect_units", "uncertainty", "p_value",
    "multiplicity_handling", "missing_data", "adverse_events",
    "risk_of_bias", "limitations", "curation_status",
]

REVIEW_DECISIONS = {"agree", "disagree", "not_assessed"}
ADJUDICATION_DECISIONS = {"include", "exclude", "hold"}
REQUIRED_FOR_ADJUDICATION = (
    "source_snapshot_path", "source_file_sha256", "source_locator_type", "source_locator",
    "source_quote", "reviewer_1_id", "reviewer_1_decision",
    "reviewer_2_id", "reviewer_2_decision", "adjudicator_id",
    "adjudication_decision", "adjudication_rationale",
    "study_id", "study_family_id", "species", "model_system",
    "biological_unit", "n_total", "n_per_arm", "analysis_population",
    "intervention", "comparator", "dose_route_timing", "endpoint_role",
    "endpoint_name", "endpoint_definition", "endpoint_timepoint",
    "effect_estimate", "effect_units", "uncertainty", "p_value",
    "multiplicity_handling", "missing_data", "adverse_events",
    "risk_of_bias", "limitations",
)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON file {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def _read_jsonl(path: Path) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ValueError(f"cannot read JSONL file {path}: {exc}") from exc
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON in {path}:{line_number}: {exc}") from exc
        if not isinstance(record, dict) or not isinstance(record.get("id"), str):
            raise ValueError(f"{path}:{line_number} must be an object with a string id")
        if record["id"] in records:
            raise ValueError(f"duplicate CardiAtlas record id: {record['id']}")
        if record.get("record_type") not in {"evidence", "therapeutic_product"}:
            raise ValueError(f"unsupported record_type at {path}:{line_number}")
        records[record["id"]] = record
    if not records:
        raise ValueError(f"{path} contains no records")
    return records


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def prepare_workpapers(
    casebook_path: Path, atlas_bundle_path: Path, output_dir: Path
) -> dict[str, Any]:
    casebook = _read_json(casebook_path)
    records = _read_jsonl(atlas_bundle_path)
    cases = casebook.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("casebook must contain a non-empty cases array")

    rows: list[dict[str, str]] = []
    case_ids: set[str] = set()
    referenced_ids: set[str] = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("each case must be an object")
        case_id = case.get("case_id")
        if not isinstance(case_id, str) or not case_id or case_id in case_ids:
            raise ValueError(f"case_id must be non-empty and unique: {case_id!r}")
        case_ids.add(case_id)
        refs = case.get("curated_record_refs")
        if not isinstance(refs, dict):
            raise ValueError(f"{case_id}: curated_record_refs are required")
        product_id = refs.get("product_record_id")
        evidence_ids = refs.get("evidence_record_ids")
        if not isinstance(product_id, str) or not isinstance(evidence_ids, list) or not evidence_ids:
            raise ValueError(f"{case_id}: product and evidence references are required")
        product = records.get(product_id)
        if product is None or product.get("record_type") != "therapeutic_product":
            raise ValueError(f"{case_id}: missing therapeutic product {product_id}")
        if product.get("name") != case.get("product_name"):
            raise ValueError(f"{case_id}: product name does not match CardiAtlas")
        linked_evidence = set(product.get("evidence_ids", []))
        if len(set(evidence_ids)) != len(evidence_ids):
            raise ValueError(f"{case_id}: duplicate evidence references")
        if not set(evidence_ids) <= linked_evidence:
            raise ValueError(f"{case_id}: evidence refs are not linked from product")

        for evidence_id in evidence_ids:
            evidence = records.get(evidence_id)
            if evidence is None or evidence.get("record_type") != "evidence":
                raise ValueError(f"{case_id}: missing evidence record {evidence_id}")
            for field in ("source_identifier", "citation", "source_url"):
                if not isinstance(evidence.get(field), str) or not evidence[field].strip():
                    raise ValueError(f"{case_id}: {evidence_id} lacks {field}")
            context = evidence.get("context")
            context = context if isinstance(context, dict) else {}
            row = {field: "" for field in WORKPAPER_FIELDS}
            row.update({
                "case_id": case_id,
                "product_id": product_id,
                "product_name": str(product.get("name", "")),
                "product_modality": str(product.get("modality", "not_reported")),
                "indication_context": str(case.get("indication_context", "not_reported")),
                "evidence_id": evidence_id,
                "evidence_name": str(evidence.get("name", "")),
                "source_type": str(evidence.get("source_type", "not_reported")),
                "source_identifier": str(evidence.get("source_identifier", "")),
                "citation": str(evidence.get("citation", "")),
                "source_url": str(evidence.get("source_url", "")),
                "claimed_year": str(evidence.get("year", "not_reported")),
                "claimed_evidence_level": str(evidence.get("evidence_level", "not_reported")),
                "claimed_polarity": str(evidence.get("polarity", "not_reported")),
                "claimed_extracted_claim": str(evidence.get("extracted_claim", "")),
                "source_as_of_date": str(context.get("as_of_date", "not_reported")),
                "n_total": "not_reported",
                "n_per_arm": "not_reported",
                "species": str(evidence.get("organism", "not_reported")),
                "model_system": str(evidence.get("tissue", "not_reported")),
                "analysis_population": "not_reported",
                "comparator": "not_reported",
                "dose_route_timing": "not_reported",
                "effect_estimate": "not_reported",
                "uncertainty": "not_reported",
                "p_value": "not_reported",
                "multiplicity_handling": "not_reported",
                "missing_data": "not_reported",
                "adverse_events": "not_reported",
                "risk_of_bias": "not_assessed",
                "limitations": " | ".join(evidence.get("limitations", [])) if isinstance(evidence.get("limitations"), list) else "not_reported",
                "curation_status": "pending",
            })
            rows.append(row)
            referenced_ids.add(evidence_id)

    output_dir.mkdir(parents=True, exist_ok=True)
    workpaper_path = output_dir / "therapeutic_evidence_adjudication.csv"
    with workpaper_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=WORKPAPER_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    inventory = {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "casebook_path": str(casebook_path),
        "casebook_sha256": _sha256(casebook_path),
        "atlas_bundle_path": str(atlas_bundle_path),
        "atlas_bundle_sha256": _sha256(atlas_bundle_path),
        "case_count": len(case_ids),
        "evidence_row_count": len(rows),
        "unique_evidence_record_count": len(referenced_ids),
        "source_inventory": [
            {
                "case_id": row["case_id"],
                "product_id": row["product_id"],
                "evidence_id": row["evidence_id"],
                "source_identifier": row["source_identifier"],
                "source_type": row["source_type"],
                "source_url": row["source_url"],
                "source_sha256": None,
                "retrieval_status": "not_fetched",
                "adjudication_status": "pending",
            }
            for row in rows
        ],
        "policy": {
            "source_discovery_is_not_admission": True,
            "no_effect_or_denominator_is_inferred": True,
            "unknown_is_not_zero": True,
            "sponsor_reported_is_not_independent_verification": True,
            "two_independent_reviews_and_adjudication_required": True,
            "cross_stratum_pooling_forbidden": True,
        },
        "limitations": [
            "The generated CSV is a blank human-curation workpaper, not an admitted benchmark.",
            "Metadata copied from CardiAtlas are leads for verification, not source-adjudicated facts.",
            "Source snapshots must be fetched and hashed; a URL or citation alone is insufficient.",
            "Not-reported and not-assessed values must remain explicit; never replace them with zero.",
        ],
    }
    inventory_path = output_dir / "source_inventory.json"
    inventory_path.write_text(
        json.dumps(inventory, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    report = {
        "status": "curation_required",
        "ready_for_benchmark_admission": False,
        "case_count": len(case_ids),
        "evidence_rows": len(rows),
        "unreviewed_rows": len(rows),
        "blockers": [
            "No source has been independently adjudicated by two reviewers.",
            "No source snapshot receipts or exact page/table/figure locators are attached.",
            "No benchmark record has passed the primary-source evidence schema.",
        ],
        "outputs": [workpaper_path.name, inventory_path.name],
    }
    report_path = output_dir / "preparation_report.json"
    report_path.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


def validate_adjudication_workpaper(path: Path) -> dict[str, Any]:
    """Fail-closed check for completed CSV rows; never creates benchmark records."""
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing_columns = sorted(set(WORKPAPER_FIELDS) - set(reader.fieldnames or []))
        if missing_columns:
            raise ValueError("missing workpaper columns: " + ", ".join(missing_columns))
        rows = list(reader)

    blockers: list[str] = []
    ready_rows = 0
    for index, row in enumerate(rows, 2):
        label = f"row {index} ({row.get('evidence_id') or 'unknown'})"
        missing = [key for key in REQUIRED_FOR_ADJUDICATION if not row.get(key, "").strip()]
        if missing:
            blockers.append(f"{label}: missing " + ", ".join(missing))
            continue

        row_blockers: list[str] = []
        digest = row["source_file_sha256"].lower()
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            row_blockers.append(f"{label}: source_file_sha256 is not valid SHA-256")
        else:
            workpaper_root = path.parent.resolve()
            snapshot = (workpaper_root / row["source_snapshot_path"]).resolve()
            try:
                snapshot.relative_to(workpaper_root)
            except ValueError:
                row_blockers.append(f"{label}: source snapshot path escapes the workpaper directory")
            else:
                if not snapshot.is_file():
                    row_blockers.append(f"{label}: source snapshot file does not exist")
                elif _sha256(snapshot) != digest:
                    row_blockers.append(f"{label}: source snapshot SHA-256 does not match receipt")
        if row["reviewer_1_decision"] not in REVIEW_DECISIONS:
            row_blockers.append(f"{label}: invalid reviewer_1_decision")
        if row["reviewer_2_decision"] not in REVIEW_DECISIONS:
            row_blockers.append(f"{label}: invalid reviewer_2_decision")
        if row["reviewer_1_id"] == row["reviewer_2_id"]:
            row_blockers.append(f"{label}: independent reviewers must be distinct")
        if row["adjudication_decision"] not in ADJUDICATION_DECISIONS:
            row_blockers.append(f"{label}: invalid adjudication_decision")
        if row["adjudication_decision"] == "include" and (
            row["reviewer_1_decision"] != "agree"
            or row["reviewer_2_decision"] != "agree"
        ):
            row_blockers.append(f"{label}: include requires both reviewers to agree")
        if row["curation_status"] != "primary_source_adjudicated":
            row_blockers.append(f"{label}: curation_status is not primary_source_adjudicated")
        if row["source_locator_type"] not in {"page", "section", "table", "figure", "supplement", "registry_field"}:
            row_blockers.append(f"{label}: source_locator_type is not a recognized exact locator")
        risk_label = row["risk_of_bias"].strip().lower()
        if risk_label in {"", "not_assessed", "not_reported", "pending"}:
            row_blockers.append(f"{label}: risk_of_bias must be assessed or explicitly declared not assessable with rationale")
        if risk_label in {"not_assessable", "not assessable"} and row["limitations"].strip().lower() in {"", "not_reported", "not_assessed"}:
            row_blockers.append(f"{label}: a not-assessable risk-of-bias decision requires a rationale in limitations")
        if row_blockers:
            blockers.extend(row_blockers)
        else:
            ready_rows += 1

    return {
        "status": "ready_for_manual_benchmark_review" if rows and not blockers else "blocked",
        "ready_for_benchmark_admission": False,
        "rows": len(rows),
        "rows_passing_workpaper_checks": ready_rows,
        "blockers": blockers,
        "next_gate": "An independent second-stage reviewer must verify endpoint comparability, study-family grouping, biological denominators, and risk of bias before a benchmark manifest is created.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--casebook", type=Path, required=True)
    parser.add_argument("--atlas-bundle", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--validate-adjudications", action="store_true")
    args = parser.parse_args()
    if args.validate_adjudications:
        report = validate_adjudication_workpaper(args.output_dir / "therapeutic_evidence_adjudication.csv")
        target = args.output_dir / "adjudication_validation.json"
        target.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    else:
        report = prepare_workpapers(args.casebook, args.atlas_bundle, args.output_dir)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report.get("status") != "blocked" else 2


if __name__ == "__main__":
    raise SystemExit(main())
