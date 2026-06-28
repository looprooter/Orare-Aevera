"""Phase 12.5 — solar accuracy history artifact."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from DATA.paths import paths


def build_solar_accuracy_history() -> dict[str, Any]:
    from COSMOLOGY.observatory.solar_accuracy_audit import build_solar_accuracy_report

    report = build_solar_accuracy_report()
    entry = {
        "phase": "phase12.5",
        "generated_utc": report["generated_utc"],
        "historical_delta_lambda_deg": report.get("historical_delta_lambda_deg"),
        "full_drift_grid_delta_lambda_deg": report.get("full_drift_grid_delta_lambda_deg"),
        "epoch_of_max_abs_error": report.get("epoch_of_max_abs_error"),
    }

    prior: list[dict[str, Any]] = []
    hist_path = paths.audits / "solar_accuracy_history.json"
    if hist_path.is_file():
        try:
            existing = json.loads(hist_path.read_text(encoding="utf-8"))
            prior = existing.get("entries", [])
        except (json.JSONDecodeError, OSError):
            prior = []

    entries = prior + [entry]
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.5",
        "entries": entries,
        "latest": entry,
    }


def write_solar_accuracy_history(path: Path | None = None) -> str:
    out = path or paths.audits / "solar_accuracy_history.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_solar_accuracy_history(), indent=2), encoding="utf-8")
    return str(out)
