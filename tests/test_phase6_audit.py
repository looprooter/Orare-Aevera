"""Phase 6 audit artifact structure tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "DATA"


@pytest.fixture(scope="module")
def accuracy_report() -> dict:
    path = DATA / "audits" / "accuracy_report.json"
    if not path.exists():
        pytest.skip("Run scripts/generate_phase6_audit.py first")
    return json.loads(path.read_text(encoding="utf-8"))


def test_accuracy_report_has_all_bodies(accuracy_report: dict) -> None:
    for body in (
        "sun",
        "moon",
        "mercury",
        "venus",
        "earth",
        "mars",
        "jupiter",
        "saturn",
        "uranus",
        "neptune",
        "pluto",
    ):
        assert body in accuracy_report["bodies"]


def test_accuracy_report_statistics(accuracy_report: dict) -> None:
    sun = accuracy_report["bodies"]["sun"]["statistics"]
    assert "delta_lambda" in sun
    assert sun["delta_lambda"]["n"] >= 1


def test_scorecard_exists() -> None:
    path = DATA / "audits" / "scorecard.json"
    assert path.exists()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert "overall_accuracy" in data or "overall_accuracy_score" in data
    if "legacy_fields" in data:
        assert "overall_accuracy_score" in data["legacy_fields"]


def test_constants_registry() -> None:
    path = DATA / "reference" / "constants_registry.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    names = {c["name"] for c in data["constants"]}
    assert "J2000_JD" in names
    assert "TT_MINUS_TAI_SECONDS" in names


def test_theory_registry() -> None:
    path = DATA / "reference" / "theory_registry.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    models = {m["model"] for m in data["models"]}
    assert "VSOP87" in models
    assert "Meeus_Ch47" in models
