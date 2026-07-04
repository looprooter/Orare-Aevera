#!/usr/bin/env python3
"""
Execution Phase 03 — Cross-Environment Certification (read-only).

Verifies Runtime Attestation correctness. Does NOT modify runtime, UAEC, build, or Metro.
"""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.dist_layout import ARTIFACT_DESKTOP, ARTIFACT_FRONTEND, ARTIFACT_UNIFIED, CI_CURRENT

SCHEMA = "orae-execution-certification/v1"
REPORT_PATH = CI_CURRENT / "aevara_execution_certification_report.json"

LEGACY_STRINGS = (
    "installRoot",
    "resolveInstallRoot",
    "assertValidInstallation",
    "install_manifest",
    "emitBootstrapTrace",
)

UAEC_FILES = {
    "engine.wasm": "dist/artifacts/frontend/assets/wasm/engine.wasm",
    "wasmManifest.json": "dist/artifacts/frontend/assets/wasmManifest.json",
    "aevara_state.json": "dist/artifacts/frontend/assets/aevara_state.json",
    "artifact_pack.json": "dist/artifacts/frontend/assets/artifact_pack.json",
}

CAPABILITY_TIER_A = ("calendar.now", "calendar.ast")
CAPABILITY_TIER_B = ("health", "cosmology.live")

CERTIFICATION_REQUIREMENTS = {
    "artifact_pass": [
        "UAEC files present at contract paths",
        "WASM magic header valid",
        "SHA alignment with uaec_manifest (when manifest present)",
        "resolveEngineArtifacts path reachable (HTTP or mirror)",
        "No V1 installRoot / install_manifest strings in export bundles",
    ],
    "runtime_pass": [
        "WASM module instantiated",
        "engineQuery / engineQueryOutputPtr exports verified",
        "WebAssembly.Memory initialized",
    ],
    "execution_pass": [
        "calendar.now executes via executeWasmQuery",
        "Contract envelope status ok",
        "deterministic_flag true and engine_contract_version v1",
        "No host bridge required for oracle proof",
    ],
    "capability_rules": [
        "C-A (calendar.*) must be ok where WASM runs",
        "C-B (health, cosmology.live) unavailable is valid without host bridge",
        "C-B ok only where host engine bridge exists",
        "unavailable is NOT failure",
    ],
    "certified": [
        "artifact pass",
        "runtime pass",
        "execution pass",
        "capability map internally consistent with host_dependency",
    ],
}


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _sha256_file(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _http_head(url: str, timeout: float = 5.0) -> tuple[int | None, str | None]:
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.headers.get("Content-Type")
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except OSError as exc:
        return None, str(exc)


def _grep_legacy_in_bundles() -> list[str]:
    hits: list[str] = []
    bundle_dir = ARTIFACT_FRONTEND / "_expo" / "static" / "js" / "web"
    if not bundle_dir.is_dir():
        return ["frontend export bundle directory missing"]
    for bundle in bundle_dir.glob("entry-*.js"):
        text = bundle.read_text(encoding="utf-8", errors="replace")
        for legacy in LEGACY_STRINGS:
            if legacy in text:
                hits.append(f"{legacy} in {bundle.name}")
    return hits


def _artifact_checks(*, base_url: str | None = None) -> dict[str, Any]:
    checks: dict[str, Any] = {
        "uaec_files_on_disk": {},
        "http_assets": {},
        "sha_alignment": {},
        "legacy_strings": {"absent": True, "hits": []},
    }
    manifest_path = ARTIFACT_UNIFIED / "uaec_manifest.json"
    manifest: dict[str, Any] = {}
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    expo_paths = {
        "engine.wasm": ROOT / "AstroApp" / "assets" / "wasm" / "engine.wasm",
        "wasmManifest.json": ROOT / "AstroApp" / "assets" / "wasmManifest.json",
        "aevara_state.json": ROOT / "AstroApp" / "assets" / "aevara_state.json",
        "artifact_pack.json": ROOT / "AstroApp" / "assets" / "artifact_pack.json",
    }

    for name, frontend_rel in UAEC_FILES.items():
        frontend_path = ROOT / frontend_rel
        expo_path = expo_paths[name]
        checks["uaec_files_on_disk"][name] = {
            "expo": expo_path.is_file(),
            "frontend": frontend_path.is_file(),
        }
        if manifest.get("files", {}).get(name) and frontend_path.is_file():
            live = _sha256_file(frontend_path)
            expected = manifest["files"][name]
            checks["sha_alignment"][name] = live == expected

    if base_url:
        url_map = {
            "engine.wasm": "/assets/wasm/engine.wasm",
            "wasmManifest.json": "/assets/wasmManifest.json",
            "aevara_state.json": "/assets/aevara_state.json",
            "artifact_pack.json": "/assets/artifact_pack.json",
        }
        for name, url_path in url_map.items():
            status, detail = _http_head(f"{base_url.rstrip('/')}{url_path}")
            checks["http_assets"][url_path] = {"status": status, "detail": detail}

    legacy_hits = _grep_legacy_in_bundles()
    checks["legacy_strings"] = {"absent": len(legacy_hits) == 0, "hits": legacy_hits}
    return checks


def _capability_consistent(
    capabilities: dict[str, str],
    host_dependency: str,
) -> tuple[bool, list[str]]:
    issues: list[str] = []
    for key in CAPABILITY_TIER_A:
        if capabilities.get(key) not in ("ok",):
            issues.append(f"C-A {key} expected ok, got {capabilities.get(key)}")
    for key in CAPABILITY_TIER_B:
        status = capabilities.get(key)
        if host_dependency == "none" and status == "ok":
            issues.append(f"C-B {key} ok without host bridge (unexpected)")
        if status not in ("ok", "unavailable", "error", None):
            issues.append(f"C-B {key} invalid classification: {status}")
    return len(issues) == 0, issues


def _certify_result(
    *,
    env: str,
    artifact: str,
    runtime: str,
    execution: str,
    capabilities: dict[str, str],
    host_dependency: str,
    diagnostics: dict[str, Any],
    attestation_match: bool | None = None,
    attestation_mismatches: list[str] | None = None,
) -> dict[str, Any]:
    cap_ok, cap_issues = _capability_consistent(capabilities, host_dependency)
    certified = (
        artifact == "pass"
        and runtime == "pass"
        and execution == "pass"
        and cap_ok
    )
    return {
        "environment": env,
        "status": "CERTIFIED" if certified else "NOT_CERTIFIED",
        "artifact": artifact,
        "runtime": runtime,
        "execution": execution,
        "capabilities": capabilities,
        "capability_tiers": {
            "C-A": {k: capabilities.get(k) for k in CAPABILITY_TIER_A},
            "C-B": {k: capabilities.get(k) for k in CAPABILITY_TIER_B},
        },
        "host_dependency": host_dependency,
        "capability_consistent": cap_ok,
        "capability_issues": cap_issues,
        "attestation_match": attestation_match,
        "attestation_mismatches": attestation_mismatches or [],
        "diagnostics": diagnostics,
    }


def _run_node_verification() -> dict[str, Any]:
    script = ROOT / "scripts" / "audit" / "execution_certification" / "node_verify.ts"
    proc = subprocess.run(
        ["npx", "tsx", str(script)],
        cwd=ROOT / "AstroApp",
        capture_output=True,
        text=True,
        check=False,
        shell=True,
    )
    if proc.returncode != 0:
        return {
            "artifact": "fail",
            "runtime": "fail",
            "execution": "not_run",
            "capabilities": {},
            "host_dependency": "none",
            "diagnostics": {"error": proc.stderr or proc.stdout},
        }
    data = json.loads(proc.stdout)
    return {
        "artifact": data["artifact"],
        "runtime": data["runtime"],
        "execution": data["execution"],
        "capabilities": data["capabilities"],
        "host_dependency": data["host_dependency"],
        "diagnostics": data,
    }


def _tauri_verification() -> dict[str, Any]:
    attestation = _load_attestation_file("_tauri_attestation.json")
    artifact_checks = _artifact_checks()
    desktop_wasm = ARTIFACT_DESKTOP / "frontend" / "dist" / "assets" / "wasm" / "engine.wasm"
    tauri_exe = ARTIFACT_DESKTOP / "tauri" / "OraeAevara.exe"
    disk_ok = desktop_wasm.is_file()
    legacy_ok = artifact_checks["legacy_strings"]["absent"]
    independent_artifact = "pass" if (disk_ok and legacy_ok) else "fail"

    if not attestation or attestation.get("collection_method") == "not_collected":
        return {
            "artifact": independent_artifact,
            "runtime": "not_run",
            "execution": "not_run",
            "capabilities": {},
            "host_dependency": "unknown",
            "diagnostics": {
                "embedded_wasm": disk_ok,
                "tauri_binary": tauri_exe.is_file(),
                "artifact_checks": artifact_checks,
                "attestation": attestation,
                "attestation_collected": False,
                "note": "collectRuntimeAttestation not available — launch Tauri and collect _tauri_attestation.json",
            },
            "attestation_match": None,
            "attestation_mismatches": ["collectRuntimeAttestation not collected"],
        }

    levels = attestation.get("levels", {})
    capabilities = attestation.get("capabilities", {})
    host_dep = attestation.get("host_dependency", "none")
    artifact = levels.get("artifact", "fail")
    runtime = levels.get("runtime", "fail")
    execution = levels.get("oracle", levels.get("execution", "not_run"))

    mismatches: list[str] = []
    if independent_artifact == "pass" and artifact != "pass":
        mismatches.append(f"independent artifact pass but attestation reports {artifact}")
    if independent_artifact == "fail" and artifact == "pass":
        mismatches.append("attestation artifact pass but independent disk checks failed")

    return {
        "artifact": artifact,
        "runtime": runtime,
        "execution": execution,
        "capabilities": capabilities,
        "host_dependency": host_dep,
        "diagnostics": {
            "embedded_wasm": disk_ok,
            "tauri_binary": tauri_exe.is_file(),
            "artifact_checks": artifact_checks,
            "independent_artifact": independent_artifact,
            "attestation": attestation,
            "attestation_collected": True,
            "collection_method": attestation.get("collection_method"),
        },
        "attestation_match": len(mismatches) == 0,
        "attestation_mismatches": mismatches,
    }


def _load_attestation_file(name: str) -> dict[str, Any] | None:
    path = CI_CURRENT / name
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _host_verification(
    base_url: str,
    attestation: dict[str, Any] | None,
    *,
    host_label: str,
) -> dict[str, Any]:
    artifact_checks = _artifact_checks(base_url=base_url)
    http_ok = all(
        (v.get("status") == 200)
        for k, v in artifact_checks["http_assets"].items()
        if "engine.wasm" in k or k.endswith(".json")
    )
    sha_ok = all(artifact_checks["sha_alignment"].values()) if artifact_checks["sha_alignment"] else False
    legacy_ok = artifact_checks["legacy_strings"]["absent"]
    disk_ok = all(v.get("frontend") for v in artifact_checks["uaec_files_on_disk"].values())
    independent_artifact = (
        "pass"
        if (http_ok and legacy_ok and disk_ok and (sha_ok or not artifact_checks["sha_alignment"]))
        else "fail"
    )

    if not attestation or attestation.get("collection_method") == "not_collected":
        return {
            "artifact": independent_artifact,
            "runtime": "not_run",
            "execution": "not_run",
            "capabilities": {},
            "host_dependency": "none",
            "diagnostics": {
                "base_url": base_url,
                "host": host_label,
                "artifact_checks": artifact_checks,
                "independent_artifact": independent_artifact,
                "attestation": attestation,
                "attestation_collected": False,
                "note": "collectRuntimeAttestation not available in static export bundle",
            },
            "attestation_match": None,
            "attestation_mismatches": ["collectRuntimeAttestation not collected"],
        }

    levels = attestation.get("levels", {})
    capabilities = attestation.get("capabilities", {})
    host_dep = attestation.get("host_dependency", "none")
    artifact = levels.get("artifact", "fail")
    runtime = levels.get("runtime", "fail")
    execution = levels.get("oracle", levels.get("execution", "not_run"))

    mismatches: list[str] = []
    if independent_artifact == "pass" and artifact != "pass":
        mismatches.append(f"independent artifact pass but attestation reports {artifact}")
    if independent_artifact == "fail" and artifact == "pass":
        mismatches.append("attestation artifact pass but independent HTTP/disk checks failed")

    return {
        "artifact": artifact,
        "runtime": runtime,
        "execution": execution,
        "capabilities": capabilities,
        "host_dependency": host_dep,
        "diagnostics": {
            "base_url": base_url,
            "host": host_label,
            "artifact_checks": artifact_checks,
            "independent_artifact": independent_artifact,
            "attestation": attestation,
            "attestation_collected": True,
        },
        "attestation_match": len(mismatches) == 0,
        "attestation_mismatches": mismatches,
    }


def _discover_url(ports: list[int], probe_path: str) -> str | None:
    for port in ports:
        url = f"http://127.0.0.1:{port}{probe_path}"
        status, _ = _http_head(url)
        if status == 200:
            return f"http://127.0.0.1:{port}"
    return None


def _cross_environment_summary(environments: dict[str, Any]) -> dict[str, Any]:
    return {
        "capability_tier_pattern": {
            "browser_expected": {"C-A": "ok", "C-B": "unavailable"},
            "node_expected": {"C-A": "ok", "C-B": "ok"},
        },
        "observed": {
            name: {
                "status": env.get("status"),
                "artifact": env.get("artifact"),
                "runtime": env.get("runtime"),
                "execution": env.get("execution"),
                "C-A": env.get("capability_tiers", {}).get("C-A"),
                "C-B": env.get("capability_tiers", {}).get("C-B"),
                "host_dependency": env.get("host_dependency"),
            }
            for name, env in environments.items()
        },
        "note": (
            "Different capability tiers across hosts are correct when internally consistent. "
            "UNAVAILABLE is not failure."
        ),
    }


def run_certification() -> dict[str, Any]:
    environments: dict[str, Any] = {}

    node_data = _run_node_verification()
    environments["node"] = _certify_result(env="node", **node_data)

    static_att = _load_attestation_file("_browser_static_attestation.json")
    static_url = _discover_url([8772, 8081, 19006], "/assets/wasm/engine.wasm")
    if static_url:
        static_base = _host_verification(static_url, static_att, host_label="static_export")
        environments["browser_static"] = _certify_result(env="browser_static", **static_base)
    else:
        environments["browser_static"] = _certify_result(
            env="browser_static",
            artifact="fail",
            runtime="fail",
            execution="not_run",
            capabilities={},
            host_dependency="none",
            diagnostics={"error": "static web server not reachable"},
        )

    expo_att = _load_attestation_file("_expo_web_attestation.json")
    expo_url = _discover_url([8090, 8085, 8081], "/assets/wasm/engine.wasm")
    if expo_url:
        expo_base = _host_verification(expo_url, expo_att, host_label="expo_metro")
        environments["expo_web"] = _certify_result(env="expo_web", **expo_base)
    else:
        environments["expo_web"] = _certify_result(
            env="expo_web",
            artifact="fail",
            runtime="fail",
            execution="not_run",
            capabilities={},
            host_dependency="none",
            diagnostics={"error": "expo metro web server not reachable"},
        )

    tauri_data = _tauri_verification()
    environments["tauri"] = _certify_result(env="tauri", **tauri_data)

    passed = [k for k, v in environments.items() if v["status"] == "CERTIFIED"]
    failed = [k for k, v in environments.items() if v["status"] != "CERTIFIED"]

    return {
        "schema": SCHEMA,
        "timestamp": _now(),
        "execution_principle": (
            "Initialization proves the runtime exists. Execution proves the Aevaran Engine exists."
        ),
        "certification_requirements": CERTIFICATION_REQUIREMENTS,
        "environments": environments,
        "cross_environment": _cross_environment_summary(environments),
        "summary": {
            "certified": len(failed) == 0,
            "passed_environments": passed,
            "failed_environments": failed,
        },
    }


def main() -> int:
    CI_CURRENT.mkdir(parents=True, exist_ok=True)
    report = run_certification()
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Certification report -> {REPORT_PATH.relative_to(ROOT)}")
    print(f"  certified environments: {report['summary']['passed_environments']}")
    print(f"  failed environments: {report['summary']['failed_environments']}")
    return 0 if report["summary"]["certified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
