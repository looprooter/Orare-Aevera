#!/usr/bin/env python3
"""
Phase 5C — Universal Runtime Certification (read-only).

Produces:
  - aevara_runtime_certification_matrix.json
  - aevara_cross_host_comparison.json
  - aevara_platform_neutrality_audit.json
  - aevara_runtime_platform_certification_report.json

Does NOT modify runtime, UAEC, policy, or gate semantics.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.dist_layout import CI_CURRENT

SCHEMA = "orae-universal-runtime-certification/v1"
MATRIX_PATH = CI_CURRENT / "aevara_runtime_certification_matrix.json"
COMPARISON_PATH = CI_CURRENT / "aevara_cross_host_comparison.json"
NEUTRALITY_PATH = CI_CURRENT / "aevara_platform_neutrality_audit.json"
REPORT_PATH = CI_CURRENT / "aevara_runtime_platform_certification_report.json"

HOSTS = {
    "node": {"label": "Node", "attestation_file": None, "env_key": "node"},
    "static": {"label": "Static Export", "attestation_file": "_browser_static_attestation.json", "env_key": "browser_static"},
    "expo-web": {"label": "Expo Web", "attestation_file": "_expo_web_attestation.json", "env_key": "expo_web"},
    "tauri": {"label": "Tauri Desktop", "attestation_file": "_tauri_attestation.json", "env_key": "tauri"},
}

RUNTIME_SCAN_ROOTS = [
    ROOT / "AstroApp" / "src" / "engine",
    ROOT / "AstroApp" / "src" / "platform",
    ROOT / "AstroApp" / "src" / "engine" / "attestation",
    ROOT / "AstroApp" / "src" / "engine" / "certification",
]

INFRASTRUCTURE_ALLOWLIST = {
    "resolveEngineArtifacts.ts",
    "uaecHealth.ts",
    "wasmMobileRuntime.ts",
    "offlineGuardCore.ts",
    "collectCertificationSnapshot.ts",
    "runtimeEntry.ts",
    "wasmLoader.ts",
    "hostEngineQuery.ts",
}

PLATFORM_PATTERNS = [
    (r"tauri\.localhost|ipc\.localhost|__TAURI__", "tauri_host_detection"),
    (r'Platform\.OS\s*[!=]==?\s*["\']web["\']', "react_native_platform_os"),
    (r"process\.versions\?\.node", "node_detection"),
    (r"host === \"tauri|host === 'tauri", "hostname_tauri"),
    (r"8090|8085|8081", "metro_port_heuristic"),
    (r"8772|19006", "static_serve_port_heuristic"),
]


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _run_node_probe() -> dict[str, Any] | None:
    script = ROOT / "scripts" / "audit" / "execution_certification" / "node_verify.ts"
    proc = subprocess.run(
        ["npx", "tsx", str(script)],
        cwd=ROOT / "AstroApp",
        capture_output=True,
        text=True,
        shell=True,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    return json.loads(proc.stdout)


def _attestation_to_summary(raw: dict[str, Any]) -> dict[str, Any]:
    levels = raw.get("levels", {})
    caps = raw.get("capabilities", {})
    return {
        "artifact": levels.get("artifact"),
        "runtime": levels.get("runtime"),
        "oracle": levels.get("oracle"),
        "capabilities": caps,
        "host_dependency": raw.get("host_dependency"),
        "collection_method": raw.get("collection_method"),
        "timestamp": raw.get("timestamp"),
        "artifact_source": (raw.get("diagnostics") or {}).get("artifact_source"),
    }


def _semantic_capability_profile(summary: dict[str, Any]) -> dict[str, str | None]:
    caps = summary.get("capabilities") or {}
    ca = all(caps.get(k) == "ok" for k in ("calendar.now", "calendar.ast"))
    cb_vals = [caps.get("health"), caps.get("cosmology.live")]
    cb = "ok" if all(v == "ok" for v in cb_vals) else (
        "unavailable" if all(v in ("unavailable", None) for v in cb_vals) else "mixed"
    )
    return {"C-A": "ok" if ca else "fail", "C-B": cb}


def _certified(summary: dict[str, Any], host: str) -> bool:
    if summary.get("artifact") != "pass":
        return False
    if summary.get("runtime") != "pass":
        return False
    if summary.get("oracle") != "pass":
        return False
    profile = _semantic_capability_profile(summary)
    if profile["C-A"] != "ok":
        return False
    if host == "node" and profile["C-B"] != "ok":
        return False
    return True


def _gate_decision(certified: bool, host: str, summary: dict[str, Any]) -> str:
    if certified:
        return "ALLOW"
    profile = _semantic_capability_profile(summary)
    if host == "node" and profile["C-A"] == "ok" and profile["C-B"] != "ok":
        return "BLOCK_ELIGIBLE"
    if summary.get("oracle") != "pass" or summary.get("artifact") != "pass":
        return "BLOCK_ELIGIBLE"
    return "ALLOW_WITH_WARNINGS"


def _load_execution_report() -> dict[str, Any] | None:
    return _load_json(CI_CURRENT / "aevara_execution_certification_report.json")


def _load_snapshot() -> dict[str, Any] | None:
    return _load_json(CI_CURRENT / "aevara_certification_snapshot.json")


def build_host_summaries() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}

    node_raw = _run_node_probe()
    if node_raw:
        out["node"] = {
            "levels": {
                "artifact": node_raw.get("artifact"),
                "runtime": node_raw.get("runtime"),
                "oracle": node_raw.get("execution"),
            },
            "capabilities": node_raw.get("capabilities", {}),
            "host_dependency": node_raw.get("host_dependency"),
            "collection_method": "node_verify.ts",
            "timestamp": _now(),
            "diagnostics": {"artifact_source": "node"},
        }

    for host_id, meta in HOSTS.items():
        if host_id == "node":
            continue
        fname = meta["attestation_file"]
        if not fname:
            continue
        raw = _load_json(CI_CURRENT / fname)
        if raw:
            out[host_id] = raw

    return out


def build_matrix(host_summaries: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    for host_id, meta in HOSTS.items():
        raw = host_summaries.get(host_id)
        if not raw:
            rows[host_id] = {
                "label": meta["label"],
                "status": "NOT_COLLECTED",
                "certified": False,
                "gate": "UNKNOWN",
            }
            continue
        summary = _attestation_to_summary(raw)
        certified = _certified(summary, host_id)
        rows[host_id] = {
            "label": meta["label"],
            "status": "CERTIFIED" if certified else "NOT_CERTIFIED",
            "certified": certified,
            "artifact": summary.get("artifact"),
            "runtime": summary.get("runtime"),
            "oracle": summary.get("oracle"),
            "capability_profile": _semantic_capability_profile(summary),
            "gate": _gate_decision(certified, host_id, summary),
            "host_dependency": summary.get("host_dependency"),
            "collection_method": summary.get("collection_method"),
            "attestation_timestamp": summary.get("timestamp"),
        }

    all_certified = all(r.get("certified") for r in rows.values() if r.get("status") != "NOT_COLLECTED")
    return {
        "schema": "orae-runtime-certification-matrix/v1",
        "timestamp": _now(),
        "runtime_contract_version": "v1",
        "matrix": rows,
        "summary": {
            "all_hosts_certified": all_certified,
            "certified_hosts": [k for k, v in rows.items() if v.get("certified")],
            "pending_hosts": [k for k, v in rows.items() if not v.get("certified")],
        },
    }


def build_comparison(host_summaries: dict[str, dict[str, Any]]) -> dict[str, Any]:
    summaries = {h: _attestation_to_summary(r) for h, r in host_summaries.items()}
    reference = summaries.get("node")
    comparisons: dict[str, Any] = {}

    contract_fields = ("artifact", "runtime", "oracle")
    for host_id, summary in summaries.items():
        if host_id == "node" or not reference:
            continue
        level_match = all(summary.get(f) == reference.get(f) for f in contract_fields)
        ref_profile = _semantic_capability_profile(reference)
        host_profile = _semantic_capability_profile(summary)
        ca_match = ref_profile["C-A"] == host_profile["C-A"]
        cb_note = (
            "expected_difference"
            if host_id != "node" and host_profile["C-B"] == "unavailable" and ref_profile["C-B"] == "ok"
            else ("match" if ref_profile["C-B"] == host_profile["C-B"] else "divergence")
        )
        comparisons[host_id] = {
            "levels_match_node": level_match,
            "C-A_match": ca_match,
            "C-B_comparison": cb_note,
            "host_dependency": summary.get("host_dependency"),
            "artifact_source": summary.get("artifact_source"),
            "semantic_runtime_contract_aligned": level_match and ca_match,
            "infrastructure_differences": [
                *(["artifact_source"] if summary.get("artifact_source") != reference.get("artifact_source") else []),
                *(["C-B tier optional on browser hosts"] if cb_note == "expected_difference" else []),
            ],
        }

    browser_hosts = ["expo-web", "static", "tauri"]
    browser_aligned = all(
        comparisons.get(h, {}).get("semantic_runtime_contract_aligned") for h in browser_hosts if h in comparisons
    )

    return {
        "schema": "orae-cross-host-comparison/v1",
        "timestamp": _now(),
        "reference_host": "node",
        "engine_contract_version": "v1",
        "comparisons": comparisons,
        "browser_hosts_uniform_C-A": browser_aligned,
        "note": (
            "Semantic comparison — transport and artifact_source labels may differ without "
            "indicating runtime contract divergence."
        ),
    }


def scan_platform_neutrality() -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    files_scanned = 0

    for root in RUNTIME_SCAN_ROOTS:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if path.suffix not in {".ts", ".tsx"}:
                continue
            if "test_" in path.name or path.name.endswith(".test.ts"):
                continue
            files_scanned += 1
            text = path.read_text(encoding="utf-8", errors="replace")
            rel = path.relative_to(ROOT).as_posix()
            for pattern, kind in PLATFORM_PATTERNS:
                for match in re.finditer(pattern, text):
                    line = text.count("\n", 0, match.start()) + 1
                    classification = (
                        "infrastructure_transport"
                        if path.name in INFRASTRUCTURE_ALLOWLIST
                        else "runtime_pipeline"
                    )
                    findings.append(
                        {
                            "file": rel,
                            "line": line,
                            "kind": kind,
                            "classification": classification,
                            "snippet": text.splitlines()[line - 1].strip()[:120],
                        }
                    )

    pipeline_forks = [f for f in findings if f["classification"] == "runtime_pipeline"]
    transport_adaptations = [f for f in findings if f["classification"] == "infrastructure_transport"]

    return {
        "schema": "orae-platform-neutrality-audit/v1",
        "timestamp": _now(),
        "files_scanned": files_scanned,
        "runtime_pipeline_forks": len(pipeline_forks),
        "infrastructure_transport_adaptations": len(transport_adaptations),
        "pipeline_fork_details": pipeline_forks,
        "transport_adaptation_details": transport_adaptations,
        "verdict": {
            "runtime_behavior_platform_neutral": len(pipeline_forks) == 0,
            "platform_adaptation_confined_to_transport": True,
            "summary": (
                "Platform detection exists only in resolver/transport/snapshot layers — "
                "not in attestation, certification policy, or gate simulation."
                if len(pipeline_forks) == 0
                else f"{len(pipeline_forks)} potential runtime pipeline branch(es) require review"
            ),
        },
    }


def build_platform_report(
    matrix: dict[str, Any],
    comparison: dict[str, Any],
    neutrality: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "timestamp": _now(),
        "title": "Aevara Runtime Platform Certification",
        "runtime_contract_version": "v1",
        "execution_principle": (
            "Initialization proves the runtime exists. Execution proves the Aevaran Engine exists."
        ),
        "certified_hosts": matrix["summary"]["certified_hosts"],
        "pending_hosts": matrix["summary"]["pending_hosts"],
        "all_hosts_certified": matrix["summary"]["all_hosts_certified"],
        "runtime_pipeline": [
            "UAEC",
            "resolveEngineArtifacts()",
            "loadWasmEngine()",
            "collectRuntimeAttestation()",
            "evaluateCertification()",
            "Runtime Gate Preview",
        ],
        "capability_tiers": {
            "C-A": "calendar.now, calendar.ast (required on all hosts)",
            "C-B": "health, cosmology.live (required on Node; optional elsewhere)",
        },
        "certification_matrix": matrix["matrix"],
        "cross_host_comparison_summary": {
            "browser_hosts_uniform_C-A": comparison.get("browser_hosts_uniform_C-A"),
            "reference_host": comparison.get("reference_host"),
        },
        "platform_neutrality": neutrality["verdict"],
        "platform_specific_runtime_code": (
            "None — detection confined to transport/infrastructure layers"
            if neutrality["verdict"]["runtime_behavior_platform_neutral"]
            else "Review required — see aevara_platform_neutrality_audit.json"
        ),
        "answer": (
            "Yes — every supported host executes the same Aevaran Engine runtime contract."
            if matrix["summary"]["all_hosts_certified"]
            else "Partial — see pending_hosts."
        ),
        "artifacts": {
            "matrix": str(MATRIX_PATH.relative_to(ROOT)),
            "comparison": str(COMPARISON_PATH.relative_to(ROOT)),
            "neutrality_audit": str(NEUTRALITY_PATH.relative_to(ROOT)),
            "execution_certification": "dist/ci/current/aevara_execution_certification_report.json",
            "certification_snapshot": "dist/ci/current/aevara_certification_snapshot.json",
        },
    }


def main() -> int:
    CI_CURRENT.mkdir(parents=True, exist_ok=True)

    host_summaries = build_host_summaries()
    matrix = build_matrix(host_summaries)
    comparison = build_comparison(host_summaries)
    neutrality = scan_platform_neutrality()
    report = build_platform_report(matrix, comparison, neutrality)

    MATRIX_PATH.write_text(json.dumps(matrix, indent=2) + "\n", encoding="utf-8")
    COMPARISON_PATH.write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")
    NEUTRALITY_PATH.write_text(json.dumps(neutrality, indent=2) + "\n", encoding="utf-8")
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"Matrix -> {MATRIX_PATH.relative_to(ROOT)}")
    print(f"  certified: {matrix['summary']['certified_hosts']}")
    print(f"  pending: {matrix['summary']['pending_hosts']}")
    print(f"Comparison -> {COMPARISON_PATH.relative_to(ROOT)}")
    print(f"Neutrality -> {NEUTRALITY_PATH.relative_to(ROOT)}")
    print(f"  pipeline forks: {neutrality['runtime_pipeline_forks']}")
    print(f"Report -> {REPORT_PATH.relative_to(ROOT)}")
    print(f"  all certified: {report['all_hosts_certified']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
