#!/usr/bin/env python3
"""Phase 10.9F — Full installer rebuild + end-to-end temporal validation gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASTROAPP = ROOT / "AstroApp"
STAGED_WASM = ASTROAPP / "assets" / "wasm" / "engine.wasm"
DIST_WASM = ROOT / "dist" / "wasm" / "engine.wasm"
PACK_PATH = ROOT / "wasm" / "calendar" / "artifact_pack.json"
FREEZE_LOCK = ROOT / "contract" / "freeze" / "contract.freeze.lock.json"
ENGINE_VERSION = ROOT / "engine" / "engine_version.py"
CALENDAR_ARTIFACT_RS = ROOT / "wasm" / "src" / "calendar_artifact.rs"
LIB_RS = ROOT / "wasm" / "src" / "lib.rs"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run(cmd: list[str], *, cwd: Path | None = None) -> int:
    print(f"\n>> {' '.join(cmd)}")
    if sys.platform == "win32" and cmd and cmd[0] == "npm":
        cmd = ["npm.cmd", *cmd[1:]]
    proc = subprocess.run(cmd, cwd=cwd or ROOT, shell=False)
    return proc.returncode


def read_engine_version_sha() -> str | None:
    text = ENGINE_VERSION.read_text(encoding="utf-8")
    match = re.search(r'WASM_ENGINE_SHA256[^"]*"([a-f0-9]{64})"', text)
    return match.group(1) if match else None


def read_freeze_sha() -> str | None:
    if not FREEZE_LOCK.is_file():
        return None
    doc = json.loads(FREEZE_LOCK.read_text(encoding="utf-8"))
    return doc.get("wasm_artifact_sha256")


def validate_bundle_graph(*, require_dist: bool) -> list[str]:
    errors: list[str] = []

    if not STAGED_WASM.is_file():
        errors.append(f"missing staged WASM: {STAGED_WASM}")
        return errors

    if require_dist and not DIST_WASM.is_file():
        errors.append(f"missing dist WASM: {DIST_WASM} — run build_wasm_engine.py")
        return errors

    staged_sha = sha256_file(STAGED_WASM)
    engine_sha = read_engine_version_sha()
    freeze_sha = read_freeze_sha()

    if require_dist:
        dist_sha = sha256_file(DIST_WASM)
        if staged_sha != dist_sha:
            errors.append("staged WASM SHA != dist/wasm/engine.wasm SHA")

    if engine_sha and staged_sha != engine_sha:
        errors.append("staged WASM SHA != engine_version.py WASM_ENGINE_SHA256")

    if freeze_sha and staged_sha != freeze_sha:
        errors.append("staged WASM SHA != contract.freeze.lock.json wasm_artifact_sha256")

    if not PACK_PATH.is_file():
        errors.append(f"missing calendar artifact pack: {PACK_PATH}")
    else:
        pack = json.loads(PACK_PATH.read_text(encoding="utf-8"))
        if pack.get("artifact_id") != "calendar_v1-1-1":
            errors.append("artifact pack artifact_id must be calendar_v1-1-1")
        panels = pack.get("month_panels") or []
        if len(panels) != 444:
            errors.append(f"artifact pack must contain 444 month panels (got {len(panels)})")

    if CALENDAR_ARTIFACT_RS.is_file():
        src = CALENDAR_ARTIFACT_RS.read_text(encoding="utf-8")
        if "pack().now" in src:
            errors.append("calendar_artifact.rs must not reference pack().now at runtime")
        if 'get("now")' in src:
            errors.append("calendar_artifact.rs must not load pack.now from JSON at runtime")

    if LIB_RS.is_file():
        src = LIB_RS.read_text(encoding="utf-8")
        start = src.find("fn execute")
        end = src.find("\nfn write_output", start)
        execute_body = src[start:end] if start >= 0 else ""
        if "golden_map" in execute_body:
            errors.append("lib.rs execute() must not call golden_map at runtime")

    wasm_core = ASTROAPP / "src" / "engine" / "wasmEngineCore.ts"
    if wasm_core.is_file():
        core = wasm_core.read_text(encoding="utf-8")
        if "orae_host_utc_unix_ms" not in core:
            errors.append("wasmEngineCore.ts missing orae_host_utc_unix_ms host injection")
        if "orae_host_engine_query" not in core:
            errors.append("wasmEngineCore.ts missing orae_host_engine_query host injection")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 10.9F temporal validation gate")
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Run scripts/build_wasm_engine.py before validation",
    )
    parser.add_argument(
        "--skip-rebuild-check",
        action="store_true",
        help="Do not require dist/wasm/engine.wasm (staged-only validation)",
    )
    parser.add_argument(
        "--with-installer-staging",
        action="store_true",
        help="Also run validate_windows_installer_protocol.py --staging-only when artifacts exist",
    )
    args = parser.parse_args()

    if args.rebuild:
        code = _run([sys.executable, "scripts/build_wasm_engine.py"])
        if code != 0:
            print("\nPHASE_10_9F_FAILED at wasm_rebuild", file=sys.stderr)
            return code

    print("=== Phase 10.9F bundle graph validation ===")
    graph_errors = validate_bundle_graph(require_dist=not args.skip_rebuild_check)
    if graph_errors:
        for err in graph_errors:
            print(f"  FAIL {err}", file=sys.stderr)
        print("\nPHASE_10_9F_FAILED at bundle_graph", file=sys.stderr)
        return 1
    print("  ok bundle graph (SHA, artifact, runtime graph, host injection)")

    steps: list[tuple[str, list[str]]] = [
        ("test_temporal_firewall", ["npm", "run", "test:temporal-firewall"]),
        ("test_phase_10_9f_e2e", ["npm", "run", "test:phase-10-9f-e2e-temporal"]),
        ("test_strict_contract", ["npm", "run", "test:strict-contract"]),
        ("test_contract_parity", ["npm", "run", "test:contract-parity"]),
    ]

    for name, cmd in steps:
        code = _run(cmd, cwd=ASTROAPP)
        if code != 0:
            print(f"\nPHASE_10_9F_FAILED at {name}", file=sys.stderr)
            return code

    if args.with_installer_staging:
        setup = ROOT / "dist" / "windows" / "OraeAevara_Setup.exe"
        if setup.is_file():
            code = _run(
                [sys.executable, "scripts/validate_windows_installer_protocol.py", "--staging-only"],
            )
            if code != 0:
                print("\nPHASE_10_9F_FAILED at windows_installer_staging", file=sys.stderr)
                return code
        else:
            print("  skip windows installer staging (OraeAevara_Setup.exe not present)")

    print("\nPHASE_10_9F_VALIDATION_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
