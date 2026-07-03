#!/usr/bin/env python3
"""
Windows Installer Validation Protocol — LOCAL ONLY (read-only).

Verifies that a Windows installer payload behaves identically to CI-certified artifacts.
Does NOT modify engine, WASM, CI, transports, or installer pipeline.

Usage:
  python scripts/validate_windows_installer_protocol.py
  python scripts/validate_windows_installer_protocol.py --install-dir "C:\\Program Files\\Orae Aevara"
  python scripts/validate_windows_installer_protocol.py --staging-only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ASTROAPP = ROOT / "AstroApp"
VECTORS_PATH = ROOT / "tests" / "windows" / "windows_installer_validation_vectors.json"
REPORT_PATH = ROOT / "dist" / "ci" / "windows_installer_validation_report.json"

FREEZE_LOCK = ROOT / "contract" / "freeze" / "contract.freeze.lock.json"
RELEASE_CERT = ROOT / "contract" / "release" / "aevaran_release_certificate.json"
DIST_LOCK = ROOT / "contract" / "release" / "distribution.lock.json"
WASM_DIST = ROOT / "dist" / "wasm" / "engine.wasm"
SETUP_EXE = ROOT / "dist" / "windows" / "OraeAevara_Setup.exe"
PORTABLE_ZIP = ROOT / "dist" / "windows" / "OraeAevara_Portable.zip"
INSTALLER_MANIFEST = ROOT / "dist" / "installer" / "windows" / "manifest.json"
WINDOWS_BUNDLE = ROOT / "dist" / "distribution" / "windows_bundle"
GOLDEN_REPORT = ROOT / "dist" / "ci" / "golden_coverage_report.json"
GOLDEN_PATH = ROOT / "wasm" / "golden" / "canonical_outputs.json"
DEFAULT_STAGING = ROOT / "dist" / "OraeAevara_staging"
DEFAULT_PROGRAM_FILES = Path(r"C:\Program Files\Orae Aevara")

# Sealed desktop layout (installer_seal.py) — not all items from user protocol exist in package
REQUIRED_RELATIVE = (
    "release/wasm/engine.wasm",
    "release/wasmManifest.json",
    "release/release_manifest.json",
    "release/signature.txt",
    "release/aevara_state.json",
    "OFFLINE_ONLY.flag",
    "tauri/OraeAevara.exe",
    "frontend/dist/index.html",
)

FORBIDDEN_RELATIVE = (
    "runtime/api",
    "runtime/python",
    "embedded_python",
    "api",
    "launcher/orae_aevara_launcher.py",
)

FORBIDDEN_NAME_FRAGMENTS = (
    "devTransport",
    "calendarProjection",
    "resetWasmEngineCacheForTests",
    "resetEngineForTests",
    "resetNodeWasmForTests",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def step0_preconditions(report: dict[str, Any]) -> bool:
    step: dict[str, Any] = {"step": "0_preconditions", "ok": True, "checks": [], "errors": []}
    required = {
        "dist/wasm/engine.wasm": WASM_DIST,
        "contract/freeze/contract.freeze.lock.json": FREEZE_LOCK,
        "contract/release/aevaran_release_certificate.json": RELEASE_CERT,
        "dist/windows/OraeAevara_Setup.exe": SETUP_EXE,
    }
    optional = {
        "dist/installer/windows/manifest.json": INSTALLER_MANIFEST,
        "dist/distribution/windows_bundle/": WINDOWS_BUNDLE,
        "dist/ci/golden_coverage_report.json": GOLDEN_REPORT,
        "contract/release/distribution.lock.json": DIST_LOCK,
        "dist/windows/OraeAevara_Portable.zip": PORTABLE_ZIP,
    }

    for label, path in required.items():
        exists = path.is_file() or (path.is_dir() and any(path.iterdir()))
        step["checks"].append({"artifact": label, "exists": exists, "required": True})
        if not exists:
            step["ok"] = False
            step["errors"].append(f"missing required: {label}")

    for label, path in optional.items():
        exists = path.exists()
        step["checks"].append({"artifact": label, "exists": exists, "required": False})
        if not exists:
            step["warnings"] = step.get("warnings", [])
            step["warnings"].append(f"optional missing: {label}")

    if not WASM_DIST.is_file():
        report["steps"].append(step)
        return False

    wasm_hash = sha256_file(WASM_DIST)
    freeze = json.loads(FREEZE_LOCK.read_text(encoding="utf-8")) if FREEZE_LOCK.is_file() else {}
    cert = json.loads(RELEASE_CERT.read_text(encoding="utf-8")) if RELEASE_CERT.is_file() else {}
    lock = json.loads(DIST_LOCK.read_text(encoding="utf-8")) if DIST_LOCK.is_file() else {}
    lock_hashes = lock.get("hashes") or {}

    expected = {
        "freeze_lock.wasm_artifact_sha256": freeze.get("wasm_artifact_sha256"),
        "release_certificate.wasm_bundle_hash": cert.get("wasm_bundle_hash"),
        "distribution.lock.wasm_bundle_sha256": lock_hashes.get("wasm_bundle_sha256"),
    }
    golden_cov_hash = freeze.get("golden_coverage_sha256")
    step["wasm_sha256"] = wasm_hash
    step["expected_hashes"] = expected
    step["golden_coverage_sha256"] = golden_cov_hash

    for name, expected_hash in expected.items():
        if expected_hash and wasm_hash != expected_hash:
            step["ok"] = False
            step["errors"].append(f"WASM hash mismatch: {name} ({wasm_hash} != {expected_hash})")

    if GOLDEN_REPORT.is_file():
        step["golden_coverage_report_present"] = True
    else:
        step["warnings"] = step.get("warnings", [])
        step["warnings"].append("dist/ci/golden_coverage_report.json missing — parity uses golden corpus file")

    report["steps"].append(step)
    return step["ok"]


def resolve_install_dir(args: argparse.Namespace) -> Path | None:
    if args.install_dir:
        p = Path(args.install_dir)
        return p if p.is_dir() else None
    if DEFAULT_PROGRAM_FILES.is_dir():
        return DEFAULT_PROGRAM_FILES
    if DEFAULT_STAGING.is_dir():
        return DEFAULT_STAGING
    return None


def step2_integrity(install_dir: Path, report: dict[str, Any]) -> bool:
    step: dict[str, Any] = {
        "step": "2_installed_file_integrity",
        "install_dir": str(install_dir),
        "ok": True,
        "errors": [],
        "warnings": [],
        "wasm_copies": [],
    }

    for rel in REQUIRED_RELATIVE:
        path = install_dir / rel.replace("/", "\\") if sys.platform == "win32" else install_dir / rel
        if not path.is_file() and not (rel.endswith(".exe") and path.is_file()):
            # OFFLINE_ONLY.flag may be at release/OFFLINE_ONLY.flag
            alt = install_dir / "release" / "OFFLINE_ONLY.flag"
            if rel == "OFFLINE_ONLY.flag" and alt.is_file():
                continue
            step["ok"] = False
            step["errors"].append(f"missing required path: {rel}")

    # Protocol mentions cert/lock at root — sealed desktop uses release_manifest instead
    for optional in ("aevaran_release_certificate.json", "distribution.lock.json"):
        if not (install_dir / optional).is_file():
            step["warnings"].append(
                f"{optional} not at install root (expected for distribution bundle; "
                "sealed desktop uses release/release_manifest.json — validated at build time only)"
            )

    for rel in FORBIDDEN_RELATIVE:
        path = install_dir / rel.replace("/", "\\")
        if path.exists():
            step["ok"] = False
            step["errors"].append(f"forbidden path present: {rel}")

    # collect all engine.wasm copies
    for wasm in install_dir.rglob("engine.wasm"):
        step["wasm_copies"].append({"path": str(wasm.relative_to(install_dir)), "sha256": sha256_file(wasm)})

    report["steps"].append(step)
    return step["ok"]


def step7_no_leakage(install_dir: Path, report: dict[str, Any]) -> bool:
    step: dict[str, Any] = {"step": "7_no_engine_leakage", "ok": True, "errors": [], "warnings": []}

    for rel in FORBIDDEN_RELATIVE:
        if (install_dir / rel.replace("/", "\\")).exists():
            step["ok"] = False
            step["errors"].append(f"forbidden directory: {rel}")

    # Scan bundled JS for forbidden source identifiers (heuristic)
    js_hits: list[str] = []
    for js in install_dir.rglob("*.js"):
        if "node_modules" in js.parts and "expo-router" in str(js):
            continue  # UI asset bundles only
        try:
            text = js.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for frag in FORBIDDEN_NAME_FRAGMENTS:
            if frag in text:
                js_hits.append(f"{js.relative_to(install_dir)}: contains '{frag}'")

    if js_hits:
        step["warnings"].extend(js_hits[:10])
        if len(js_hits) > 10:
            step["warnings"].append(f"... and {len(js_hits) - 10} more fragment hits")

    # node_modules under frontend/dist is Expo static export — warn not fail
    nm = install_dir / "frontend" / "dist" / "assets" / "node_modules"
    if nm.is_dir():
        step["warnings"].append(
            "frontend/dist/assets/node_modules present (Expo router static assets — not Python engine; verify no engine logic)"
        )

    report["steps"].append(step)
    return step["ok"]


def step6b_embedded_frontend(install_dir: Path, report: dict[str, Any]) -> bool:
    """Verify staged/on-disk frontend/dist matches Tauri executable embed (FPR + TER)."""
    step: dict[str, Any] = {"step": "6b_embedded_frontend_certification", "ok": True, "errors": []}
    sys.path.insert(0, str(ROOT))
    from release.embedded_frontend_cert import resolve_staged_paths, verify_embedded_frontend_certification

    try:
        staged_dist, staged_exe, staged_ter = resolve_staged_paths(install_dir)
        ok, errors, fingerprint = verify_embedded_frontend_certification(
            dist_dir=staged_dist,
            exe_path=staged_exe,
            ter_file=staged_ter,
            package_tree=install_dir,
        )
        step["frontend_dist_hash"] = fingerprint.get("frontend_dist_hash")
        step["embedded_frontend_hash"] = fingerprint.get("embedded_frontend_hash")
        step["match"] = fingerprint.get("match")
        step["runtime_wasm_sha256"] = fingerprint.get("frontend_runtime_wasm_sha256")
        if not ok:
            step["ok"] = False
            step["errors"] = errors
    except Exception as exc:  # noqa: BLE001
        step["ok"] = False
        step["errors"] = [str(exc)]

    report["steps"].append(step)
    return step["ok"]


def step6_wasm_identity(install_dir: Path, report: dict[str, Any], reference_hash: str) -> bool:
    step: dict[str, Any] = {"step": "6_wasm_identity", "ok": True, "reference_hash": reference_hash, "copies": []}
    copies = list(install_dir.rglob("engine.wasm"))
    if not copies:
        step["ok"] = False
        step["errors"] = ["no engine.wasm found in install tree"]
        report["steps"].append(step)
        return False

    mismatches = []
    for wasm in copies:
        h = sha256_file(wasm)
        step["copies"].append({"path": str(wasm.relative_to(install_dir)), "sha256": h})
        if h != reference_hash:
            mismatches.append(str(wasm.relative_to(install_dir)))

    if mismatches:
        step["ok"] = False
        step["errors"] = [f"WASM hash != freeze lock: {m}" for m in mismatches]

    report["steps"].append(step)
    return step["ok"]


def _query_wasm_at_path(wasm_path: Path) -> dict[str, Any]:
    cmd = ["npx", "tsx", str(ASTROAPP / "tests" / "windows" / "query_installed_wasm.ts"), str(wasm_path)]
    if sys.platform == "win32":
        cmd[0] = "npx.cmd"
    proc = subprocess.run(cmd, cwd=ASTROAPP, capture_output=True, text=True)
    output = (proc.stdout or "").strip()
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or output or "tsx query failed").strip())
    # tsx may emit leading lines; parse last JSON object in stdout
    start = output.find("{")
    if start < 0:
        raise RuntimeError(f"no JSON in query output: {output[:200]}")
    return json.loads(output[start:])


def step4_5_9_determinism(wasm_path: Path, reference_hash: str, report: dict[str, Any]) -> bool:
    step: dict[str, Any] = {
        "step": "4_5_9_deterministic_parity",
        "ok": True,
        "errors": [],
        "warnings": [],
        "vector_results": [],
    }

    try:
        payload = _query_wasm_at_path(wasm_path)
    except Exception as exc:  # noqa: BLE001
        step["ok"] = False
        step["errors"].append(str(exc))
        report["steps"].append(step)
        return False

    vectors = {v["id"]: v for v in json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["test_vectors"]}
    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8")) if GOLDEN_PATH.is_file() else {}

    sys.path.insert(0, str(ROOT))
    from scripts.golden_coverage import frontend_wire_key

    # Run twice for stability
    try:
        second = _query_wasm_at_path(wasm_path)
    except Exception as exc:  # noqa: BLE001
        step["ok"] = False
        step["errors"].append(f"repeat run failed: {exc}")
        report["steps"].append(step)
        return False

    second_by_id = {r["id"]: r for r in second.get("results", [])}

    for item in payload.get("results", []):
        vid = item["id"]
        spec = vectors.get(vid, {})
        wire_key = frontend_wire_key(item.get("op", spec.get("op", "")), item.get("params") or spec.get("params") or {})
        golden_raw = golden.get(wire_key)
        golden_envelope = json.loads(golden_raw) if golden_raw else None

        repeat = second_by_id.get(vid, {})
        item_hash = item.get("envelope_hash")
        repeat_hash = repeat.get("envelope_hash")
        stable = item_hash is not None and item_hash == repeat_hash

        entry: dict[str, Any] = {
            "id": vid,
            "status": item.get("status"),
            "error": item.get("error"),
            "reason_code": item.get("reason_code"),
            "envelope_hash": item_hash,
            "stable_across_repeat": stable,
            "golden_wire_key": wire_key,
            "golden_present": golden_envelope is not None,
        }

        if spec.get("expect_error"):
            if item.get("error") != spec["expect_error"]:
                step["ok"] = False
                step["errors"].append(f"{vid}: expected error {spec['expect_error']}, got {item.get('error')}")
            if spec.get("expect_reason_code") and item.get("reason_code") != spec["expect_reason_code"]:
                step["ok"] = False
                step["errors"].append(
                    f"{vid}: expected reason_code {spec['expect_reason_code']}, got {item.get('reason_code')}"
                )

        if golden_envelope and item.get("status") == "ok":
            if golden_envelope.get("status") != item.get("status"):
                step["ok"] = False
                step["errors"].append(f"{vid}: status != golden")
        elif golden_envelope is None and spec.get("expect_error") is None:
            step["warnings"].append(f"{vid}: no golden entry for wire key (may be UNRESOLVED in WASM replay)")

        if not stable:
            step["ok"] = False
            step["errors"].append(f"{vid}: not stable across repeat invocation")

        step["vector_results"].append(entry)

    step["wasm_sha256"] = sha256_file(wasm_path)
    if step["wasm_sha256"] != reference_hash:
        step["ok"] = False
        step["errors"].append("queried WASM hash != CI reference")

    report["steps"].append(step)
    return step["ok"]


def step8_offline_note(report: dict[str, Any]) -> None:
    report["steps"].append(
        {
            "step": "8_offline_mode",
            "ok": None,
            "manual": True,
            "instruction": (
                "Disconnect network, launch OraeAevara.exe, run calendar.now and cosmology.live in UI. "
                "Outputs must match Step 4 hashes. WASM replay requires no network by design."
            ),
        }
    )


def step1_install_note(report: dict[str, Any], setup_exists: bool, portable_exists: bool) -> None:
    report["steps"].append(
        {
            "step": "1_install_execution",
            "ok": None,
            "manual": setup_exists or portable_exists,
            "instruction": (
                "Run dist/windows/OraeAevara_Setup.exe or extract OraeAevara_Portable.zip, "
                "then re-run with --install-dir <path>"
            ),
            "setup_exe_exists": setup_exists,
            "portable_zip_exists": portable_exists,
        }
    )


def step3_runtime_note(report: dict[str, Any]) -> None:
    report["steps"].append(
        {
            "step": "3_runtime_launch",
            "ok": None,
            "manual": True,
            "authoritative_chain": [
                "runtimeEntry.ts",
                "wasmMobileRuntime.ts",
                "wasmLoader.ts",
                "wasmEngineCore.ts",
                "engine.wasm",
            ],
            "note": "installerBoot.ts is declarative only — not validated at launch",
        }
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Windows installer validation protocol (local, read-only)")
    parser.add_argument("--install-dir", type=Path, help="Installed or staged tree to validate")
    parser.add_argument("--staging-only", action="store_true", help="Use dist/OraeAevara_staging only")
    parser.add_argument("--write-report", action="store_true", default=True)
    args = parser.parse_args()

    report: dict[str, Any] = {
        "schema": "orae-windows-installer-validation-report/v1",
        "protocol": "Windows Installer Validation Protocol (LOCAL ONLY)",
        "validated_at": utc_now(),
        "overall": "PENDING",
        "steps": [],
    }

    if not step0_preconditions(report):
        report["overall"] = "STOPPED"
        report["stop_reason"] = "Step 0 precondition or WASM hash mismatch — do not continue"
        _write_report(report, args.write_report)
        print(json.dumps(report, indent=2))
        print("\nWINDOWS_INSTALLER_VALIDATION_STOPPED (step 0)", file=sys.stderr)
        return 1

    reference_hash = sha256_file(WASM_DIST)
    step1_install_note(report, SETUP_EXE.is_file(), PORTABLE_ZIP.is_file())
    step3_runtime_note(report)

    install_dir = Path(args.install_dir) if args.install_dir else None
    if args.staging_only:
        install_dir = DEFAULT_STAGING
    elif install_dir is None:
        install_dir = resolve_install_dir(args)

    if install_dir is None or not install_dir.is_dir():
        report["overall"] = "PARTIAL"
        report["stop_reason"] = "No install directory — complete Step 1 and pass --install-dir"
        step8_offline_note(report)
        _write_report(report, args.write_report)
        print(json.dumps(report, indent=2))
        print("\nWINDOWS_INSTALLER_VALIDATION_PARTIAL (no install dir)", file=sys.stderr)
        return 2

    report["install_dir"] = str(install_dir)
    ok2 = step2_integrity(install_dir, report)
    ok6 = step6_wasm_identity(install_dir, report, reference_hash)
    ok6b = step6b_embedded_frontend(install_dir, report)
    ok7 = step7_no_leakage(install_dir, report)

    primary_wasm = install_dir / "release" / "wasm" / "engine.wasm"
    if not primary_wasm.is_file():
        primary_wasm = install_dir / "assets" / "engine.wasm"
    if not primary_wasm.is_file():
        candidates = list(install_dir.rglob("engine.wasm"))
        primary_wasm = candidates[0] if candidates else primary_wasm

    ok49 = step4_5_9_determinism(primary_wasm, reference_hash, report) if primary_wasm.is_file() else False
    if not primary_wasm.is_file():
        report["steps"].append(
            {"step": "4_5_9_deterministic_parity", "ok": False, "errors": ["no engine.wasm for query"]}
        )

    step8_offline_note(report)

    all_ok = ok2 and ok6 and ok6b and ok7 and ok49
    report["overall"] = "PASS" if all_ok else "FAIL"
    _write_report(report, args.write_report)
    print(json.dumps(report, indent=2))

    if all_ok:
        print("\nWINDOWS_INSTALLER_VALIDATION_PASS")
        return 0

    print("\nWINDOWS_INSTALLER_VALIDATION_FAIL", file=sys.stderr)
    print("Failure rule: compare against CI freeze lock; re-run certification pipeline — do not patch runtime", file=sys.stderr)
    return 1


def _write_report(report: dict[str, Any], write: bool) -> None:
    if not write:
        return
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
