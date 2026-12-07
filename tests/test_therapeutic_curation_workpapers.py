import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

# The package is installed from src/, while this test exercises a repository script.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.prepare_therapeutic_curation import (
    REQUIRED_FOR_ADJUDICATION,
    WORKPAPER_FIELDS,
    prepare_workpapers,
    validate_adjudication_workpaper,
)


def _inputs(tmp_path):
    casebook = {
        "benchmark_id": "test-casebook",
        "version": "1.0",
        "cases": [{
            "case_id": "candidate-a",
            "product_name": "Candidate A",
            "modality": "cell_therapy",
            "indication_context": "post-infarction repair",
            "curated_record_refs": {
                "product_record_id": "product-a",
                "evidence_record_ids": ["evidence-a"],
            },
        }],
    }
    product = {
        "record_type": "therapeutic_product",
        "id": "product-a",
        "name": "Candidate A",
        "modality": "autologous_cell",
        "evidence_ids": ["evidence-a"],
    }
    evidence = {
        "record_type": "evidence",
        "id": "evidence-a",
        "name": "Candidate A trial report",
        "source_type": "pubmed",
        "source_identifier": "PMID:123",
        "citation": "Example primary source",
        "source_url": "https://example.org/source",
        "extracted_claim": "A claim to be checked against the primary source.",
        "year": 2025,
        "organism": "human",
        "tissue": "heart",
        "context": {"as_of_date": "2025-01-01"},
    }
    casebook_path = tmp_path / "casebook.json"
    bundle_path = tmp_path / "atlas.jsonl"
    casebook_path.write_text(json.dumps(casebook), encoding="utf-8")
    bundle_path.write_text(
        "\n".join(json.dumps(row) for row in (product, evidence)) + "\n",
        encoding="utf-8",
    )
    return casebook_path, bundle_path


def test_prepare_workpapers_preserves_unknowns_and_never_auto_admits(tmp_path):
    casebook, bundle = _inputs(tmp_path)
    output = tmp_path / "workpapers"
    report = prepare_workpapers(casebook, bundle, output)

    assert report["status"] == "curation_required"
    assert report["ready_for_benchmark_admission"] is False
    with (output / "therapeutic_evidence_adjudication.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        row = next(csv.DictReader(handle))
    assert row["evidence_id"] == "evidence-a"
    assert row["n_total"] == "not_reported"
    assert row["effect_estimate"] == "not_reported"
    assert row["curation_status"] == "pending"
    assert row["source_file_sha256"] == ""
    assert validate_adjudication_workpaper(
        output / "therapeutic_evidence_adjudication.csv"
    )["status"] == "blocked"


def test_completed_workpaper_requires_two_distinct_reviewers_and_adjudication(tmp_path):
    casebook, bundle = _inputs(tmp_path)
    output = tmp_path / "workpapers"
    prepare_workpapers(casebook, bundle, output)
    path = output / "therapeutic_evidence_adjudication.csv"

    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    row = rows[0]
    snapshot = output / "source.bin"
    snapshot.write_bytes(b"frozen public source fixture")
    row.update({field: "not_reported" for field in REQUIRED_FOR_ADJUDICATION})
    row.update({
        "source_snapshot_path": "source.bin",
        "source_file_sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest(),
        "source_locator_type": "page",
        "source_locator": "Page 4, Results",
        "source_quote": "Exact short quotation verified in the downloaded source.",
        "reviewer_1_id": "reviewer-one",
        "reviewer_1_decision": "agree",
        "reviewer_2_id": "reviewer-two",
        "reviewer_2_decision": "agree",
        "adjudicator_id": "adjudicator",
        "adjudication_decision": "include",
        "adjudication_rationale": "Primary source and endpoint hierarchy checked.",
        "risk_of_bias": "Some concerns: open-label study with an incomplete outcome subset.",
        "curation_status": "primary_source_adjudicated",
    })
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=WORKPAPER_FIELDS)
        writer.writeheader()
        writer.writerow(row)

    result = validate_adjudication_workpaper(path)
    assert result["status"] == "ready_for_manual_benchmark_review"
    assert result["ready_for_benchmark_admission"] is False
    assert result["rows_passing_workpaper_checks"] == 1


@pytest.mark.parametrize("changes, expected", [
    ({"reviewer_2_id": "reviewer-one"}, "independent reviewers must be distinct"),
    ({"source_file_sha256": "not-a-hash"}, "source_file_sha256 is not valid SHA-256"),
    ({"reviewer_2_decision": "disagree"}, "include requires both reviewers to agree"),
    ({"source_locator_type": "url-only"}, "source_locator_type is not a recognized exact locator"),
])
def test_workpaper_validator_fails_closed(tmp_path, changes, expected):
    casebook, bundle = _inputs(tmp_path)
    output = tmp_path / "workpapers"
    prepare_workpapers(casebook, bundle, output)
    path = output / "therapeutic_evidence_adjudication.csv"

    with path.open("r", encoding="utf-8", newline="") as handle:
        row = next(csv.DictReader(handle))
    snapshot = output / "source.bin"
    snapshot.write_bytes(b"frozen public source fixture")
    row.update({field: "not_reported" for field in REQUIRED_FOR_ADJUDICATION})
    row.update({
        "source_snapshot_path": "source.bin",
        "source_file_sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest(),
        "source_locator_type": "page",
        "source_locator": "Page 4",
        "source_quote": "Exact source quotation checked by reviewer.",
        "reviewer_1_id": "reviewer-one",
        "reviewer_1_decision": "agree",
        "reviewer_2_id": "reviewer-two",
        "reviewer_2_decision": "agree",
        "adjudicator_id": "adjudicator",
        "adjudication_decision": "include",
        "adjudication_rationale": "Primary source checked.",
        "risk_of_bias": "Some concerns: outcome reporting is incomplete.",
        "curation_status": "primary_source_adjudicated",
    })
    row.update(changes)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=WORKPAPER_FIELDS)
        writer.writeheader()
        writer.writerow(row)

    result = validate_adjudication_workpaper(path)
    assert result["status"] == "blocked"
    assert any(expected in message for message in result["blockers"])


def test_rejects_unlinked_or_missing_evidence_ids(tmp_path):
    casebook, bundle = _inputs(tmp_path)
    raw = json.loads(casebook.read_text(encoding="utf-8"))
    raw["cases"][0]["curated_record_refs"]["evidence_record_ids"] = ["missing"]
    casebook.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ValueError, match="evidence refs are not linked from product"):
        prepare_workpapers(casebook, bundle, tmp_path / "out")


def test_colab_notebook_is_valid_json_and_python_code_cells_compile():
    notebook_path = (
        Path(__file__).resolve().parents[1]
        / "notebooks/colab/Virelion_Therapeutic_Evidence_Curation.ipynb"
    )
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    assert notebook["nbformat"] == 4
    assert isinstance(notebook.get("cells"), list)
    code_cells = [cell for cell in notebook["cells"] if cell.get("cell_type") == "code"]
    assert code_cells
    for number, cell in enumerate(code_cells, 1):
        compile("".join(cell["source"]), f"colab_cell_{number}", "exec")



def test_rejects_source_snapshot_path_traversal(tmp_path):
    casebook, bundle = _inputs(tmp_path)
    output = tmp_path / "workpapers"
    prepare_workpapers(casebook, bundle, output)
    path = output / "therapeutic_evidence_adjudication.csv"

    with path.open("r", encoding="utf-8", newline="") as handle:
        row = next(csv.DictReader(handle))
    row.update({field: "not_reported" for field in REQUIRED_FOR_ADJUDICATION})
    row.update({
        "source_snapshot_path": "../outside.bin",
        "source_file_sha256": "c" * 64,
        "source_locator_type": "page",
        "source_locator": "Page 1",
        "source_quote": "Exact source quotation.",
        "reviewer_1_id": "reviewer-one",
        "reviewer_1_decision": "agree",
        "reviewer_2_id": "reviewer-two",
        "reviewer_2_decision": "agree",
        "adjudicator_id": "adjudicator",
        "adjudication_decision": "include",
        "adjudication_rationale": "Primary source checked.",
        "risk_of_bias": "Some concerns: attrition and lack of blinding.",
        "curation_status": "primary_source_adjudicated",
    })
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=WORKPAPER_FIELDS)
        writer.writeheader()
        writer.writerow(row)

    result = validate_adjudication_workpaper(path)
    assert result["status"] == "blocked"
    assert any("source snapshot path escapes" in message for message in result["blockers"])
