"""Phase 12.25 — ELP reference frame and p,q audits (diagnostic only)."""

from __future__ import annotations

import json

from COSMOLOGY.observatory.elp_coordinate_lineage import build_elp_coordinate_lineage
from COSMOLOGY.observatory.elp_documentation_trace import build_elp_documentation_trace
from COSMOLOGY.observatory.elp_pq_audit import build_elp_pq_audit
from COSMOLOGY.observatory.elp_reference_frame_audit import build_elp_reference_frame_audit
from scripts.generate_phase12_25_audit import write_all_phase12_25_audits
from DATA.paths import paths


def test_reference_frame_audit_identifies_stage0():
    audit = build_elp_reference_frame_audit()
    means = audit["summary"]["mean_abs_delta_lambda_deg_by_interpretation"]
    assert means["j2000_mean_dynamical_ecliptic"] > means["elp_internal_reference"]
    assert means["j2000_mean_dynamical_ecliptic"] > means["accumulated_precession_mean_equinox"]
    assert "ELP2000-82B internal reference" in audit["summary"]["oracle_stage0_frame"]


def test_documentation_trace_answers_explicit_questions():
    trace = build_elp_documentation_trace()
    answers = trace["explicit_answers"]
    assert "elp82b_2" in answers["what_does_elp82b_2_claim_to_output"]
    assert "elp2000_geocentric_moon" in answers["what_does_oracle_currently_output"]
    assert len(trace["quantity_trace"]) >= 8


def test_pq_audit_raw_is_best_for_horizons():
    audit = build_elp_pq_audit()
    assert audit["diagnosis"]["raw_no_pq_is_best"] is True
    assert audit["diagnosis"]["forward_pq_degrades_horizons"] is True


def test_pq_audit_oracle_imcce_parity_at_j2000():
    audit = build_elp_pq_audit()
    j2000 = next(r for r in audit["per_epoch"] if r["epoch_id"] == "j2000")
    for v in j2000["variants"]:
        d = abs(v["oracle_vs_imcce"]["delta_lambda_arcsec"])
        assert d < 1e-3, v["variant_id"]


def test_coordinate_lineage_has_full_chain():
    lineage = build_elp_coordinate_lineage()
    assert len(lineage["lineage"]) >= 7
    chain = lineage["measured_j2000_lineage"]["stage_chain"]
    assert len(chain) == 6
    raw_hz = abs(chain[0]["horizons_delta"]["delta_lambda_deg"])
    pq_hz = abs(chain[1]["horizons_delta"]["delta_lambda_deg"])
    assert raw_hz < pq_hz


def test_phase12_25_audit_artifacts_exist():
    write_all_phase12_25_audits()
    for name in (
        "elp_reference_frame_audit.json",
        "elp_documentation_trace.json",
        "elp_pq_audit.json",
        "elp_coordinate_lineage.json",
    ):
        path = paths.audits / name
        assert path.is_file(), name
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("phase") == "phase12.25"
        assert "generated_utc" in data
