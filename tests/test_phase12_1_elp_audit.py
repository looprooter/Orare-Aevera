"""Phase 12.1 — ELP parity audits (no production changes)."""

from __future__ import annotations

import json

import pytest

from COSMOLOGY.observatory.elp_parity import (
    build_elp_argument_audit,
    build_elp_parity_report,
    write_all_elp_audits,
)
from DATA.paths import paths


def test_fundamental_arguments_match_reference():
    audit = build_elp_argument_audit()
    for rec in audit["per_epoch"]:
        assert rec["arguments_match_reference"]


def test_parity_internal_oracle_vs_imcce_near_j2000():
    report = build_elp_parity_report()
    near = [r for r in report["per_epoch"] if abs(r["julian_century_tt"]) < 0.5]
    assert near, "expected epochs within |T| < 0.5 cy"
    for rec in near:
        d = abs(rec["internal_frame_arcsec"]["delta_lon_arcsec"])
        # Aevaran serie-A/B eccentricity factors cause sub-arcsec deltas vs bare IMCCE
        assert d < 2.0, (rec["epoch_id"], d)


def test_elp_audit_artifacts_exist():
    write_all_elp_audits()
    for name in (
        "elp_argument_audit.json",
        "elp_unit_audit.json",
        "elp_series_audit.json",
        "elp_correction_audit.json",
        "elp_timescale_audit.json",
        "elp_error_growth.json",
        "elp_parity_report.json",
    ):
        path = paths.audits / name
        assert path.is_file(), name
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "generated_utc" in data
