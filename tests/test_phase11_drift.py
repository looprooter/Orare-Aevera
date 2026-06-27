"""Phase 11 drift validation tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS, POSITION_THRESHOLDS_KM

REPO = Path(__file__).resolve().parents[1]
DRIFT_DIR = REPO / "DATA" / "horizons" / "drift_validation"
AUDITS = REPO / "DATA" / "audits"


@pytest.fixture(scope="module")
def drift_audit() -> dict:
    path = AUDITS / "drift_audit.json"
    if not path.exists():
        pytest.skip("Run scripts/generate_phase11_audit.py first")
    return json.loads(path.read_text(encoding="utf-8"))


def test_drift_validation_epochs_present() -> None:
    """At least legacy epochs must be present; full campaign may need --fetch."""
    manifest = DRIFT_DIR / "manifest.json"
    if not manifest.exists():
        pytest.skip("Run scripts/fetch_drift_validation.py --all")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert data.get("phase") == "phase11"
    assert len(data.get("files", [])) >= 10


def test_drift_audit_schema(drift_audit: dict) -> None:
    assert drift_audit["phase"] == "phase11"
    assert "per_epoch_records" in drift_audit
    assert "summary_by_body" in drift_audit
    epochs_seen = {r["epoch_id"] for r in drift_audit["per_epoch_records"]}
    assert "j2000" in epochs_seen
    assert "epoch_1900" in epochs_seen


def test_accuracy_envelope_thresholds() -> None:
    path = AUDITS / "accuracy_envelope.json"
    if not path.exists():
        pytest.skip("Run generate_phase11_audit.py")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["phase"] == "phase11"
    for body, env in data.get("bodies", {}).items():
        for t in POSITION_THRESHOLDS_KM:
            key = f"threshold_{t}_km"
            assert key in env or env.get("status") == "no_vector_data"


def test_barycentric_stability_finite() -> None:
    path = AUDITS / "barycentric_stability_report.json"
    if not path.exists():
        pytest.skip("Run generate_phase11_audit.py")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data.get("overall_finite") is True
    for year, ep in data.get("epochs", {}).items():
        assert ep.get("finite") is True, f"year {year}: {ep.get('issues')}"


def test_scientific_validity_measured_only() -> None:
    path = AUDITS / "scientific_validity_statement.json"
    if not path.exists():
        pytest.skip("Run generate_phase11_audit.py")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert "No calibration was applied" in data.get("disclaimer", "")
    assert data.get("tested_time_span", {}).get("year_range") == "1600–3000"


def test_history_append_only() -> None:
    path = AUDITS / "planetary_accuracy_history.json"
    if not path.exists():
        pytest.skip("Run generate_phase11_audit.py")
    data = json.loads(path.read_text(encoding="utf-8"))
    phases = {e.get("phase") for e in data.get("entries", [])}
    assert "phase11" in phases


def test_drift_curves_exist() -> None:
    curves = AUDITS / "drift_curves"
    if not curves.is_dir():
        pytest.skip("Run generate_phase11_audit.py")
    for name in (
        "planetary_position_drift.json",
        "planetary_velocity_drift.json",
        "lunar_drift.json",
        "barycentric_drift.json",
    ):
        assert (curves / name).is_file()
