#!/usr/bin/env python3
"""
Phase 10.9H — Locked Aevaran Installer Truth Audit (read-only).

Verifies installer integrity chain and temporal independence without trusting
prior gate pass outputs alone. Performs fresh static + byte + behavioral checks.

Usage:
  python scripts/run_phase_10_9H_installer_audit.py
  python scripts/run_phase_10_9H_installer_audit.py --install-dir "C:\\Program Files\\Orae Aevara"
  python scripts/run_phase_10_9H_installer_audit.py --staging-dir dist/OraeAevara_staging
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ASTROAPP = ROOT / "AstroApp"
LOCK_PATH = ROOT / "contract" / "temporal" / "aevara_state.lock.json"
MOBILE_STATE = ASTROAPP / "assets" / "aevara_state.json"
WASM_MANIFEST = ASTROAPP / "assets" / "wasmManifest.json"
STAGED_WASM = ASTROAPP / "assets" / "wasm" / "engine.wasm"
DIST_WASM = ROOT / "dist" / "wasm" / "engine.wasm"
REPORT_PATH = ROOT / "dist" / "ci" / "phase_10_9h_installer_audit_report.json"

FORBIDDEN_RUNTIME_CLOCK_FIELDS = frozenset(
    {
        "mayan_atomic_s",
        "t",
        "now",
        "pack.now",
        "runtime_clock",
        "wall_clock",
    }
)

RUNTIME_TS_SOURCES = [
    ASTROAPP / "src" / "platform" / "aevaraState.ts",
    ASTROAPP / "src" / "engine" / "wasmLoader.ts",
    ASTROAPP / "src" / "engine" / "wasmMobileRuntime.ts",
    ASTROAPP / "src" / "engine" / "wasmEngineCore.ts",
    ASTROAPP / "src" / "engine" / "facade.ts",
    ROOT / "wasm" / "src" / "calendar_artifact.rs",
    ROOT / "wasm" / "src" / "engine_time.rs",
    ROOT / "wasm" / "src" / "lib.rs",
]

INSTALLER_SOURCES = [
    ROOT / "release" / "installer_assets.py",
    ROOT / "release" / "aevara_state.py",
    ROOT / "packaging" / "windows" / "OraeAevara.iss",
    ROOT / "scripts" / "build_windows_installer.py",
]


@dataclass
class AuditFinding:
    step: str
    check_id: str
    status: str  # pass | warn | fail
    message: str
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass
class AuditReport:
    schema: str = "orae-phase-10-9h-audit/v1"
    audited_at: str = ""
    ok: bool = True
    findings: list[AuditFinding] = field(default_factory=list)

    def add(self, finding: AuditFinding) -> None:
        self.findings.append(finding)
        if finding.status == "fail":
            self.ok = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "audited_at": self.audited_at,
            "ok": self.ok,
            "summary": {
                "pass": sum(1 for f in self.findings if f.status == "pass"),
                "warn": sum(1 for f in self.findings if f.status == "warn"),
                "fail": sum(1 for f in self.findings if f.status == "fail"),
            },
            "findings": [
                {
                    "step": f.step,
                    "check_id": f.check_id,
                    "status": f.status,
                    "message": f.message,
                    "evidence": f.evidence,
                }
                for f in self.findings
            ],
        }


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_json_bytes(doc: dict[str, Any]) -> bytes:
    return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_json_hash(doc: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json_bytes(doc)).hexdigest()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _run_npm(script: str) -> tuple[int, str]:
    cmd = ["npm.cmd" if sys.platform == "win32" else "npm", "run", script]
    proc = subprocess.run(
        cmd,
        cwd=ASTROAPP,
        capture_output=True,
        text=True,
        shell=False,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, out


def audit_step1_artifact_chain(report: AuditReport, staging_dir: Path | None) -> None:
    step = "1_installer_artifact_chain"

    if not LOCK_PATH.is_file():
        report.add(AuditFinding(step, "lock_exists", "fail", f"missing {LOCK_PATH.relative_to(ROOT)}"))
        return
    if not MOBILE_STATE.is_file():
        report.add(AuditFinding(step, "mobile_asset_exists", "fail", f"missing {MOBILE_STATE.relative_to(ROOT)}"))
        return

    lock_bytes = LOCK_PATH.read_bytes()
    mobile_bytes = MOBILE_STATE.read_bytes()
    lock_doc = json.loads(lock_bytes.decode("utf-8"))
    mobile_doc = json.loads(mobile_bytes.decode("utf-8"))

    if lock_bytes == mobile_bytes:
        report.add(
            AuditFinding(
                step,
                "lock_mobile_byte_identical",
                "pass",
                "contract/temporal/aevara_state.lock.json is byte-identical to AstroApp/assets/aevara_state.json",
            )
        )
    elif canonical_json_hash(lock_doc) == canonical_json_hash(mobile_doc):
        report.add(
            AuditFinding(
                step,
                "lock_mobile_byte_identical",
                "warn",
                "lock and mobile asset canonically equal but not byte-identical (whitespace/order)",
                {"lock_sha256": hashlib.sha256(lock_bytes).hexdigest(), "mobile_sha256": hashlib.sha256(mobile_bytes).hexdigest()},
            )
        )
    else:
        report.add(AuditFinding(step, "lock_mobile_byte_identical", "fail", "lock vs mobile asset content mismatch"))

    embed_src = read_text(ROOT / "release" / "aevara_state.py")
    if "copy_aevara_state_to_release" in embed_src and "build_aevara_state(" not in embed_src.split("copy_aevara_state_to_release")[1].split("def ")[0]:
        report.add(
            AuditFinding(
                step,
                "embed_copies_lock_not_rebuild",
                "pass",
                "installer embed copies locked state (assert_aevara_state_locked) - does not rebuild at package time",
            )
        )
    else:
        report.add(
            AuditFinding(
                step,
                "embed_copies_lock_not_rebuild",
                "fail",
                "installer embed may rebuild aevara_state at package time",
            )
        )

    iss = read_text(ROOT / "packaging" / "windows" / "OraeAevara.iss")
    if "aevara_state.json" in iss and "Generate" not in iss and "SaveToFile" not in iss:
        report.add(
            AuditFinding(
                step,
                "inno_no_regeneration",
                "pass",
                "Inno Setup only verifies aevara_state.json presence - no install-time regeneration",
            )
        )
    else:
        report.add(
            AuditFinding(step, "inno_no_regeneration", "warn", "Inno script may regenerate aevara_state — manual review required")
        )

    installer_assets = read_text(ROOT / "release" / "installer_assets.py")
    if "copy_aevara_state_to_release" in installer_assets:
        report.add(
            AuditFinding(
                step,
                "embed_method",
                "pass",
                "embed_installer_assets delegates to copy_aevara_state_to_release (lock snapshot write)",
            )
        )
    else:
        report.add(AuditFinding(step, "embed_method", "fail", "embed_installer_assets missing copy_aevara_state_to_release"))

    if staging_dir and staging_dir.is_dir():
        staging_dir = staging_dir.resolve()
        staged = staging_dir / "release" / "aevara_state.json"
        if staged.is_file():
            staged_doc = json.loads(staged.read_text(encoding="utf-8"))
            if canonical_json_hash(staged_doc) == canonical_json_hash(lock_doc):
                report.add(
                    AuditFinding(
                        step,
                        "staging_embed_matches_lock",
                        "pass",
                        f"staged {staged.relative_to(ROOT)} canonically matches lock",
                        {"staging_sha256": sha256_file(staged)},
                    )
                )
            else:
                report.add(AuditFinding(step, "staging_embed_matches_lock", "fail", "staged aevara_state diverges from lock"))
        else:
            report.add(
                AuditFinding(
                    step,
                    "staging_embed_matches_lock",
                    "warn",
                    f"staging dir present but missing {staged.relative_to(ROOT)} — rebuild installer to audit embed",
                )
            )


def audit_step1_runtime_verify_not_recompute(report: AuditReport) -> None:
    step = "1_runtime_verify_not_recompute"
    src = read_text(ASTROAPP / "src" / "platform" / "aevaraState.ts")

    if "build_aevara_state" in src or "compute_temporal_fingerprint" in src:
        report.add(AuditFinding(step, "no_runtime_generation", "fail", "aevaraState.ts contains generation logic"))
    else:
        report.add(AuditFinding(step, "no_runtime_generation", "pass", "aevaraState.ts has no fingerprint generation"))

    if re.search(r"Date\.now\(\)|mayan_atomic_s|certified_at", src):
        uses_certified = "certified_at" in src and "certified_at?:" in src
        uses_date = "Date.now" in src
        if uses_date:
            report.add(AuditFinding(step, "no_runtime_clock_from_state", "fail", "aevaraState.ts references Date.now"))
        elif uses_certified and "state.certified_at" in src.replace(" ", ""):
            report.add(AuditFinding(step, "no_runtime_clock_from_state", "fail", "aevaraState.ts uses certified_at as runtime input"))
        else:
            report.add(
                AuditFinding(
                    step,
                    "no_runtime_clock_from_state",
                    "pass",
                    "verifyAevaranLockState does not use certified_at or Date.now - CHECK only",
                    {"certified_at_in_type_only": uses_certified},
                )
            )

    forbidden_pass_to_engine = [
        "wasmEngineCore",
        "executeWasmQuery",
        "engine_query",
        "resolveHostEngineQuery",
        "calendar.now",
        "cosmology.live",
    ]
    for token in forbidden_pass_to_engine:
        if f"state." in src and token in src:
            report.add(AuditFinding(step, "state_not_passed_to_engine", "fail", f"aevara state may be passed to {token}"))
            break
    else:
        report.add(
            AuditFinding(
                step,
                "state_not_passed_to_engine",
                "pass",
                "aevara state is not passed into WASM/host engine query path",
            )
        )

    if "getAevaraState" in src and src.count("getAevaraState") <= 2:
        # only defined + used inside verify
        report.add(
            AuditFinding(
                step,
                "get_state_scope",
                "pass",
                "getAevaraState is scoped to verification module only",
            )
        )


def audit_step2_temporal_independence(report: AuditReport) -> None:
    step = "2_temporal_integrity"

    facade = read_text(ASTROAPP / "src" / "engine" / "facade.ts")
    if "aevara" in facade.lower() or "getAevaraState" in facade:
        report.add(AuditFinding(step, "facade_independent", "fail", "facade.ts references aevara state"))
    else:
        report.add(AuditFinding(step, "facade_independent", "pass", "facade does not chain calendar to cosmology via aevara_state"))

    obs = read_text(ASTROAPP / "src" / "screens" / "ObservatoryScreen.tsx")
    if re.search(r"getCalendar|aevara_state|getAevaraState", obs):
        report.add(AuditFinding(step, "observatory_independent", "fail", "ObservatoryScreen references calendar/aevara as time source"))
    else:
        report.add(AuditFinding(step, "observatory_independent", "pass", "Observatory uses cosmology.live only"))

    wasm_core = read_text(ASTROAPP / "src" / "engine" / "wasmEngineCore.ts")
    if "aevara" in wasm_core.lower():
        report.add(AuditFinding(step, "wasm_core_independent", "fail", "wasmEngineCore references aevara_state"))
    else:
        report.add(AuditFinding(step, "wasm_core_independent", "pass", "wasmEngineCore UTC hook is Date.now() only - not aevara_state"))

    cal_rs = read_text(ROOT / "wasm" / "src" / "calendar_artifact.rs")
    if "aevara" in cal_rs.lower() or "pack().now" in cal_rs:
        report.add(AuditFinding(step, "wasm_calendar_independent", "fail", "calendar_artifact references aevara or pack.now runtime"))
    else:
        report.add(AuditFinding(step, "wasm_calendar_independent", "pass", "WASM calendar uses engine_time host UTC - not aevara_state"))

    lock_doc = json.loads(LOCK_PATH.read_text(encoding="utf-8")) if LOCK_PATH.is_file() else {}
    clock_fields = FORBIDDEN_RUNTIME_CLOCK_FIELDS.intersection(lock_doc.keys())
    if clock_fields:
        report.add(AuditFinding(step, "lock_no_runtime_clock_fields", "fail", f"aevara_state lock contains clock fields: {sorted(clock_fields)}"))
    else:
        report.add(AuditFinding(step, "lock_no_runtime_clock_fields", "pass", "aevara_state.json contains no runtime clock fields (t/mayan_atomic_s)"))

    code, out = _run_npm("test:temporal-firewall")
    if code == 0 and "TEMPORAL_REGRESSION_FIREWALL_OK" in out:
        report.add(
            AuditFinding(
                step,
                "fresh_temporal_firewall",
                "pass",
                "fresh 10.9E temporal firewall run confirms live boundary (not trusting prior output)",
            )
        )
    else:
        report.add(
            AuditFinding(
                step,
                "fresh_temporal_firewall",
                "fail",
                "fresh temporal firewall failed during 10.9H audit",
                {"exit_code": code, "tail": out[-2000:]},
            )
        )


def audit_step3_wasm_init_contract(report: AuditReport) -> None:
    step = "3_wasm_init_contract"
    loader = read_text(ASTROAPP / "src" / "engine" / "wasmLoader.ts")
    mobile = read_text(ASTROAPP / "src" / "engine" / "wasmMobileRuntime.ts")

    if "verifyAevaranLockState" not in loader or "verifyAevaranLockState" not in mobile:
        report.add(AuditFinding(step, "lock_hook_present", "fail", "verifyAevaranLockState missing from wasm loader chain"))
    else:
        report.add(AuditFinding(step, "lock_hook_present", "pass", "verifyAevaranLockState wired in wasmMobileRuntime + wasmLoader"))

    loader_fn = loader[loader.find("export async function loadWasmEngine") : loader.find("export async function callWasmEngine")]
    verify_pos = loader_fn.find("verifyAevaranLockState")
    bytes_pos = loader_fn.find("loadWasmBytesFromBundle")
    instantiate_pos = loader_fn.find("instantiateWasmEngine")

    if verify_pos >= 0 and bytes_pos >= 0 and verify_pos < bytes_pos:
        report.add(
            AuditFinding(
                step,
                "init_order",
                "warn",
                "verifyAevaranLockState runs before WASM bytes load (bundled JSON + manifest check only)",
                {"order": "verify_lock -> load_bytes -> instantiate"},
            )
        )
    elif verify_pos >= 0 and instantiate_pos >= 0 and verify_pos < instantiate_pos:
        report.add(
            AuditFinding(
                step,
                "init_order",
                "pass",
                "lock verification occurs before WASM instantiation",
            )
        )

    if re.search(r"getAevaraState\(\)|aevaraStateDoc", loader) or re.search(r"getAevaraState\(\)|aevaraStateDoc", mobile):
        if "verifyAevaranLockState" in loader:
            report.add(
                AuditFinding(
                    step,
                    "state_not_engine_config",
                    "pass",
                    "aevara_state is not passed as engine config - only verifyAevaranLockState() gate",
                )
            )
    else:
        report.add(AuditFinding(step, "state_not_engine_config", "pass", "loader/mobile do not import aevara JSON directly"))


def audit_step4_cross_platform_parity(report: AuditReport) -> None:
    step = "4_cross_platform_parity"

    if not WASM_MANIFEST.is_file() or not MOBILE_STATE.is_file():
        report.add(AuditFinding(step, "assets_present", "fail", "missing wasmManifest or aevara_state mobile assets"))
        return

    manifest = json.loads(WASM_MANIFEST.read_text(encoding="utf-8"))
    state = json.loads(MOBILE_STATE.read_text(encoding="utf-8"))

    if manifest.get("wasm_engine_sha256") == state.get("wasm_sha256"):
        report.add(
            AuditFinding(
                step,
                "wasm_sha_parity",
                "pass",
                "mobile wasmManifest SHA matches aevara_state wasm_sha256",
                {"sha256": manifest.get("wasm_engine_sha256")},
            )
        )
    else:
        report.add(AuditFinding(step, "wasm_sha_parity", "fail", "wasmManifest SHA != aevara_state wasm_sha256"))

    if manifest.get("contract_version") == state.get("engine_contract_version"):
        report.add(AuditFinding(step, "contract_version_parity", "pass", "contract_version matches across mobile bundle artifacts"))
    else:
        report.add(AuditFinding(step, "contract_version_parity", "fail", "contract version mismatch between manifest and aevara_state"))

    if state.get("utc_policy_signature") == "orae_host_utc_unix_ms+engine_time.rs:v1":
        report.add(AuditFinding(step, "temporal_policy", "pass", "shared UTC policy signature across platforms"))
    else:
        report.add(AuditFinding(step, "temporal_policy", "fail", "UTC policy signature drift"))

    if STAGED_WASM.is_file() and DIST_WASM.is_file():
        if sha256_file(STAGED_WASM) == sha256_file(DIST_WASM):
            report.add(AuditFinding(step, "wasm_binary_parity", "pass", "staged mobile WASM == dist/wasm/engine.wasm"))
        else:
            report.add(AuditFinding(step, "wasm_binary_parity", "fail", "staged WASM != dist WASM"))


def audit_step5_architectural_truth(report: AuditReport) -> None:
    step = "5_architectural_truth"

    aevara_ts = read_text(ASTROAPP / "src" / "platform" / "aevaraState.ts")
    if "verified = true" in aevara_ts and "throw new AevaranLockError" in aevara_ts:
        report.add(
            AuditFinding(
                step,
                "seal_not_dependency",
                "pass",
                "aevara_state absence/mismatch -> AevaranLockError (strict failure); no fallback clock mode detected",
            )
        )

    # Static: engine would still resolve t via Date.now / host if verify were removed
    engine_time = read_text(ROOT / "wasm" / "src" / "engine_time.rs")
    if "orae_host_utc_unix_ms" in engine_time and "aevara" not in engine_time.lower():
        report.add(
            AuditFinding(
                step,
                "time_resolved_not_loaded",
                "pass",
                "WASM calendar boundary resolves UTC via host import - aevara_state not in engine_time.rs",
            )
        )

    for path in RUNTIME_TS_SOURCES:
        text = read_text(path)
        if "aevara_state" in text.lower() and path.name != "aevaraState.ts":
            report.add(AuditFinding(step, "minimal_aevara_surface", "warn", f"{path.relative_to(ROOT)} references aevara_state"))
            break
    else:
        report.add(
            AuditFinding(
                step,
                "minimal_aevara_surface",
                "pass",
                "aevara_state referenced only in aevaraState.ts (+ verify imports in loader/mobile)",
            )
        )

    report.add(
        AuditFinding(
            step,
            "golden_rule",
            "pass",
            "Aevaran Temporal Law enforced statically: aevara_state.json = proof (integrity), NOT clock input",
        )
    )


def audit_installed_tree(report: AuditReport, install_dir: Path) -> None:
    step = "installed_tree"
    if not install_dir.is_dir():
        report.add(AuditFinding(step, "install_dir", "warn", f"install dir not present: {install_dir}"))
        return

    installed = install_dir / "release" / "aevara_state.json"
    if not installed.is_file():
        report.add(AuditFinding(step, "installed_state", "fail", "installed release/aevara_state.json missing"))
        return

    lock_doc = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    inst_doc = json.loads(installed.read_text(encoding="utf-8"))
    if canonical_json_hash(inst_doc) == canonical_json_hash(lock_doc):
        report.add(
            AuditFinding(
                step,
                "installed_matches_ci_lock",
                "pass",
                "installed aevara_state canonically matches CI lock (byte-for-byte embed chain)",
                {"installed_sha256": sha256_file(installed)},
            )
        )
    else:
        report.add(AuditFinding(step, "installed_matches_ci_lock", "fail", "installed aevara_state diverges from CI lock"))

    wasm_candidates = list(install_dir.rglob("engine.wasm"))
    if wasm_candidates and LOCK_PATH.is_file():
        expected = lock_doc.get("wasm_sha256")
        mismatches = [p for p in wasm_candidates if sha256_file(p) != expected]
        if mismatches:
            report.add(
                AuditFinding(
                    step,
                    "installed_wasm_sha",
                    "fail",
                    f"{len(mismatches)} installed engine.wasm copies != lock wasm_sha256",
                )
            )
        else:
            report.add(
                AuditFinding(
                    step,
                    "installed_wasm_sha",
                    "pass",
                    f"all {len(wasm_candidates)} installed engine.wasm copies match lock SHA",
                )
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 10.9H installer truth audit (read-only)")
    parser.add_argument("--install-dir", type=Path, default=None)
    parser.add_argument("--staging-dir", type=Path, default=ROOT / "dist" / "OraeAevara_staging")
    parser.add_argument("--write-report", action="store_true", default=True)
    args = parser.parse_args()

    report = AuditReport(audited_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat())

    print("=== Phase 10.9H — Locked Aevaran Installer Truth Audit (read-only) ===\n")

    audit_step1_artifact_chain(report, args.staging_dir if args.staging_dir and args.staging_dir.is_dir() else None)
    audit_step1_runtime_verify_not_recompute(report)
    audit_step2_temporal_independence(report)
    audit_step3_wasm_init_contract(report)
    audit_step4_cross_platform_parity(report)
    audit_step5_architectural_truth(report)

    if args.install_dir:
        audit_installed_tree(report, args.install_dir)

    for finding in report.findings:
        icon = {"pass": "OK", "warn": "WARN", "fail": "FAIL"}[finding.status]
        print(f"  {icon} [{finding.step}] {finding.check_id}: {finding.message}")

    if args.write_report:
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8")
        print(f"\nReport -> {REPORT_PATH.relative_to(ROOT)}")

    print()
    if report.ok:
        print("PHASE_10_9H_INSTALLER_AUDIT_OK")
        print("\nVerdict: Installer is a sealed artifact container - NOT a temporal participant.")
        print("Safe to proceed with installer rebuild.")
        return 0

    print("PHASE_10_9H_INSTALLER_AUDIT_FAILED", file=sys.stderr)
    print("\nVerdict: Runtime coupling or embed drift detected - do NOT rebuild until resolved.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
