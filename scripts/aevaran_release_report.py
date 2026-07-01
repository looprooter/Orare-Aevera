#!/usr/bin/env python3
"""Unified Aevaran release report for CI (Phase 4 observability)."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "dist" / "ci" / "aevaran_release_report.json"
ASTROAPP = ROOT / "AstroApp"


def _run_step(name: str, cmd: list[str], *, cwd: Path | None = None) -> dict[str, Any]:
    if sys.platform == "win32" and cmd and cmd[0] == "npm":
        cmd = ["npm.cmd", *cmd[1:]]
    proc = subprocess.run(
        cmd,
        cwd=cwd or ROOT,
        capture_output=True,
        text=True,
    )
    return {
        "name": name,
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "stdout_tail": proc.stdout.strip()[-500:] if proc.stdout else "",
        "stderr_tail": proc.stderr.strip()[-500:] if proc.stderr else "",
    }


def _integrity_snapshot() -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from scripts.contract_integrity import compute_integrity_snapshot

    return compute_integrity_snapshot()


def _parity_snapshot_summary() -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from scripts.parity_snapshot import run_snapshot

    try:
        return run_snapshot()
    except Exception as exc:  # noqa: BLE001 — report boundary
        return {"matched": False, "error": str(exc), "mismatches": []}


def _embedded_frontend_snapshot() -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from release.embedded_frontend_cert import collect_embedded_frontend_fingerprint
    from release.frontend_provenance import ProvenanceError

    dist_dir = ROOT / "frontend" / "dist"
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        from tauri_bundle import find_tauri_cargo_binary, tauri_cargo_release_dir
    except ImportError:
        return {"match": False, "error": "tauri_bundle unavailable"}

    exe = find_tauri_cargo_binary()
    if exe is None or not dist_dir.is_dir():
        return {"match": False, "error": "frontend/dist or Tauri binary missing"}
    ter = tauri_cargo_release_dir() / ".orae-tauri-embed-stamp.json"
    try:
        fp = collect_embedded_frontend_fingerprint(
            dist_dir=dist_dir,
            exe_path=exe,
            ter_file=ter if ter.is_file() else None,
        )
        return {
            "frontend_dist_hash": fp.get("frontend_dist_hash"),
            "embedded_frontend_hash": fp.get("embedded_frontend_hash"),
            "match": fp.get("match"),
            "tree_match": fp.get("tree_match"),
            "wasm_match": fp.get("wasm_match"),
            "certified_wasm_sha256": fp.get("certified_wasm_sha256"),
            "frontend_runtime_wasm_sha256": fp.get("frontend_runtime_wasm_sha256"),
        }
    except ProvenanceError as exc:
        return {"match": False, "error": str(exc)}


def build_report(*, run_gates: bool = True) -> dict[str, Any]:
    gates: dict[str, Any] = {}
    if run_gates:
        gate_steps = [
            ("wasm_transport_lint", [sys.executable, "scripts/wasm_transport_lint.py"]),
            ("convenience_drift_scan", [sys.executable, "scripts/convenience_drift_scan.py"]),
            ("verify_contract_integrity", [sys.executable, "scripts/verify_contract_integrity.py"]),
            ("verify_golden_reproducibility", [sys.executable, "scripts/verify_golden_reproducibility.py"]),
            ("verify_contract_parity", [sys.executable, "scripts/verify_contract_parity.py"]),
            ("test_contract_parity", ["npm", "run", "test:contract-parity"]),
            ("test_strict_contract", ["npm", "run", "test:strict-contract"]),
        ]
        for name, cmd in gate_steps:
            cwd = ASTROAPP if cmd[0] in ("npm", "npm.cmd") else ROOT
            gates[name] = _run_step(name, cmd, cwd=cwd)

    integrity = _integrity_snapshot()
    parity = _parity_snapshot_summary()
    embedded_frontend = _embedded_frontend_snapshot()

    report: dict[str, Any] = {
        "schema": "orae-aevaran-release-report/v1",
        "release_version": "1.0.0",
        "engine_contract_version": "v1",
        "build_timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "hashes": {
            "contract_operations_sha256": integrity.get("contract_operations_sha256"),
            "golden_coverage_sha256": integrity.get("golden_coverage_sha256"),
            "wasm_golden_bundle_sha256": integrity.get("wasm_golden_bundle_sha256"),
            "wasm_artifact_sha256": integrity.get("wasm_artifact_sha256"),
            "engine_contract_version": integrity.get("engine_contract_version"),
        },
        "parity": {
            "matched": parity.get("matched"),
            "mismatch_count": len(parity.get("mismatches") or []),
            "unresolved_count": parity.get("unresolved_count", 0),
            "checked": parity.get("checked"),
        },
        "embedded_frontend": embedded_frontend,
        "gates": {name: step["ok"] for name, step in gates.items()} if gates else {},
        "gate_details": gates if gates else {},
        "certified_at": integrity.get("certified_at"),
        "golden_entry_count": integrity.get("golden_entry_count"),
    }

    all_gates_ok = all(gates[name]["ok"] for name in gates) if gates else True
    report["release_ready"] = (
        all_gates_ok and parity.get("matched", False) and embedded_frontend.get("match", False)
    )
    return report


def write_report(report: dict[str, Any]) -> Path:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    golden_report_src = ROOT / "dist" / "wasm" / "golden_coverage_report.json"
    golden_report_dst = REPORT_PATH.parent / "golden_coverage_report.json"
    if golden_report_src.is_file():
        golden_report_dst.write_text(golden_report_src.read_text(encoding="utf-8"), encoding="utf-8")
    return REPORT_PATH


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Generate Aevaran unified CI release report")
    parser.add_argument(
        "--skip-gates",
        action="store_true",
        help="Only write hash/parity summary without running gate subprocesses",
    )
    args = parser.parse_args()

    report = build_report(run_gates=not args.skip_gates)
    path = write_report(report)
    print(f"Wrote {path}")
    print(json.dumps(report, indent=2))

    if not report["release_ready"]:
        print("\nAEvaran_RELEASE_REPORT: NOT READY", file=sys.stderr)
        return 1

    print("\nAEvaran_RELEASE_REPORT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
