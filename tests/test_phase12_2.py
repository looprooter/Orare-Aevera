"""Phase 12.2 — ELP transformation ladder and observatory audits (diagnostic only)."""

from __future__ import annotations

import json

import pytest

from COSMOLOGY.observatory.elp_golden_tests import (
    GOLDEN_EPOCH_IDS,
    build_elp_golden_validation,
)
from COSMOLOGY.observatory.elp_transformation_ladder import build_elp_transformation_ladder
from scripts.generate_phase12_2_audit import write_all_phase12_2_audits
from DATA.paths import paths


def test_golden_epochs_oracle_matches_imcce_sub_arcsec_at_j2000():
    report = build_elp_golden_validation()
    j2000 = next(r for r in report["per_epoch"] if r["epoch_id"] == "j2000")
    raw = next(s for s in j2000["stages"] if s["stage_id"] == "stage_0_raw_elp")
    assert abs(raw["delta_lambda_arcsec"]) < 1e-3
    assert abs(raw["delta_beta_arcsec"]) < 1e-3


def test_golden_epochs_pass_within_threshold():
    report = build_elp_golden_validation()
    for rec in report["per_epoch"]:
        if abs(rec["julian_century_tt"]) > 0.5:
            continue
        for stage in rec["stages"]:
            assert stage["pass"], (rec["epoch_id"], stage["stage_id"], stage)


def test_transformation_ladder_has_all_stages():
    ladder = build_elp_transformation_ladder()
    for rec in ladder["per_epoch"]:
        stage_ids = [s["stage_id"] for s in rec["stages"]]
        assert stage_ids == [
            "stage_0_raw_elp",
            "stage_1_pq_rotation",
            "stage_2_precession",
            "stage_3_nutation",
            "stage_4_aberration",
            "stage_5_apparent",
        ]


def test_transformation_ladder_oracle_imcce_parity_persists():
    ladder = build_elp_transformation_ladder()
    j2000 = next(r for r in ladder["per_epoch"] if r["epoch_id"] == "j2000")
    for stage in j2000["stages"]:
        d = abs(stage["oracle_vs_imcce"]["delta_lambda_arcsec"])
        assert d < 1e-3, stage["stage_id"]


def test_phase12_2_audit_artifacts_exist():
    write_all_phase12_2_audits()
    for name in (
        "elp_transformation_ladder.json",
        "elp_golden_validation.json",
        "elp_validity_window.json",
        "elp_correction_breakdown.json",
    ):
        path = paths.audits / name
        assert path.is_file(), name
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("phase") == "phase12.2"
        assert "generated_utc" in data


def test_golden_epoch_ids_complete():
    assert set(GOLDEN_EPOCH_IDS) == {
        "j2000",
        "oracle_epoch",
        "winter_solstice_2012",
        "blue_moon_2026",
    }
