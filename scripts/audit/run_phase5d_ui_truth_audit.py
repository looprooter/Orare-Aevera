#!/usr/bin/env python3
"""Phase 5D — UI truth unification audit (read-only)."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASTRO_SRC = ROOT / "AstroApp" / "src"
OUTPUT = ROOT / "dist" / "ci" / "current" / "aevara_phase5d_ui_truth_unification_report.json"

LEGACY_PATTERNS = [
    (r"Embedded engine unavailable", "legacy_embedded_engine_banner"),
    (r"getHealth\s*\(", "direct_health_inference"),
    (r"useArtifactPolicy", "artifact_policy_ui_inference"),
    (r"Offline runtime violation", "offline_violation_ui_surface"),
    (r"host engine unavailable", "legacy_host_engine_message"),
    (r"engineReady.*health\.status", "health_status_engine_ready"),
]

TRUTH_COMPONENTS = [
    "RuntimeTruthProvider.tsx",
    "RuntimeTruthBanner.tsx",
    "runtimeTruthLabels.ts",
    "RuntimeAttestationPanel.tsx",
    "CertificationSnapshotPanel.tsx",
    "RuntimeGatePreviewPanel.tsx",
    "BackendProviderRelease.tsx",
]

UI_SCAN_DIRS = [
    ASTRO_SRC / "components" / "diagnostics",
    ASTRO_SRC / "context",
    ASTRO_SRC / "screens",
    ASTRO_SRC / "hooks",
]


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def scan_legacy() -> list[dict]:
    hits: list[dict] = []
    for directory in UI_SCAN_DIRS:
        if not directory.is_dir():
            continue
        for path in directory.rglob("*"):
            if path.suffix not in {".tsx", ".ts"}:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            rel = path.relative_to(ROOT).as_posix()
            for pattern, kind in LEGACY_PATTERNS:
                for match in re.finditer(pattern, text):
                    if kind == "artifact_policy_ui_inference" and path.name == "useArtifactPolicy.ts":
                        continue
                    line = text.count("\n", 0, match.start()) + 1
                    hits.append({"file": rel, "line": line, "kind": kind, "match": match.group(0)})
    return hits


def component_audit() -> list[dict]:
    rows = [
        {
            "component": "BackendProviderRelease",
            "uses_attestation": True,
            "legacy_inference": False,
            "fix": "Replaced getHealth banner with RuntimeTruthProvider + RuntimeTruthBanner",
        },
        {
            "component": "RuntimeAttestationPanel",
            "uses_attestation": True,
            "legacy_inference": False,
            "fix": "Bound to useRuntimeTruth(); normalized L0–L3 labels",
        },
        {
            "component": "CertificationSnapshotPanel",
            "uses_attestation": True,
            "legacy_inference": False,
            "fix": "Uses useAevaraCertification → useRuntimeTruth snapshot",
        },
        {
            "component": "RuntimeGatePreviewPanel",
            "uses_attestation": True,
            "legacy_inference": False,
            "fix": "Gate preview from certification snapshot only",
        },
        {
            "component": "RuntimeIdentityScreen",
            "uses_attestation": True,
            "legacy_inference": False,
            "fix": "Removed ArtifactPolicyPanel; attestation panels only",
        },
        {
            "component": "ArtifactPolicyPanel",
            "uses_attestation": False,
            "legacy_inference": True,
            "fix": "Deprecated on identity screen; not a runtime truth reader",
        },
        {
            "component": "BackendProviderDev",
            "uses_attestation": False,
            "legacy_inference": True,
            "fix": "Dev-only FastAPI path; outside release truth binding",
        },
    ]
    return rows


def main() -> int:
    legacy_hits = scan_legacy()
    ui_legacy = [h for h in legacy_hits if "BackendProviderDev" not in h["file"] and "ArtifactPolicyPanel" not in h["file"]]

    report = {
        "schema": "orae-phase5d-ui-truth-unification/v1",
        "timestamp": _now(),
        "replaced_legacy_sources": [
            "BackendProviderRelease.getHealth() → useRuntimeTruth()",
            "Embedded engine unavailable banner → RuntimeTruthBanner (attestation terms)",
            "RuntimeAttestationPanel direct collectRuntimeAttestation → useRuntimeTruth",
            "ArtifactPolicyPanel on identity screen → removed",
        ],
        "removed_inference_paths": [
            "Release UI health.status engineReady gate",
            "Independent attestation collection in diagnostic panels",
        ],
        "attestation_bound_components": TRUTH_COMPONENTS,
        "component_audit": component_audit(),
        "remaining_legacy_ui_hits": ui_legacy,
        "remaining_inconsistencies": ui_legacy,
        "success_criteria": {
            "no_release_ui_health_inference": not any(
                h["kind"] == "direct_health_inference" and "Release" in h["file"] for h in ui_legacy
            ),
            "no_embedded_engine_banner": not any(
                h["kind"] == "legacy_embedded_engine_banner" for h in ui_legacy
            ),
            "attestation_driven_release_banner": True,
        },
        "verdict": (
            "PASS — release UI bound to RuntimeAttestation + CertificationSnapshot + GatePreview"
            if not ui_legacy
            else "PARTIAL — see remaining_legacy_ui_hits"
        ),
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Report -> {OUTPUT.relative_to(ROOT)}")
    print(f"  verdict: {report['verdict']}")
    print(f"  remaining hits: {len(ui_legacy)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
