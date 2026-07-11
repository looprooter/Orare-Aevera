"""UAEC build-time validation — fail build on missing or divergent artifacts (Phase 03)."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from buildlib.constants import ROOT
from buildlib.dist_layout import ARTIFACT_UNIFIED, ARTIFACT_PYODIDE, CI_CURRENT
from buildlib.hash_utils import sha256_file
from buildlib.pyodide_bundle import PyodideBundleError, assert_cosmology_bundle_provenance
from buildlib.uaec import (
    AEAVARA_STATE,
    ARTIFACT_PACK,
    COSMOLOGY_BUNDLE,
    ENGINE_WASM,
    REQUIRED_ARTIFACTS,
    UAEC_MANIFEST,
    WASM_MANIFEST,
    expected_mirror_paths,
    load_uaec_manifest,
)

SCHEMA = "orae-uaec-validation/v1"
DEFAULT_REPORT_PATH = CI_CURRENT / "uaec_validation_report.json"

FORBIDDEN_PATHS = (
    ROOT / "AstroApp" / "assets" / "update",
    ROOT / "AstroApp" / "src" / "assets" / "wasmManifest.json",
)

FORBIDDEN_STRINGS = (
    "install_manifest.json",
    "runtime_identity.json",
    "/update/",
)


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _scan_text_for_forbidden(root: Path, *, max_files: int = 40) -> list[str]:
    hits: list[str] = []
    if not root.is_dir():
        return hits
    count = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".js", ".html", ".json", ".tsx", ".ts"}:
            continue
        count += 1
        if count > max_files:
            break
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for needle in FORBIDDEN_STRINGS:
            if needle in text and "NOT used for startup" not in text:
                hits.append(f"{_rel(path)} contains forbidden reference: {needle!r}")
    return hits


def validate_uaec_export(*, strict_mirrors: bool = True) -> dict[str, Any]:
    """
    Validate UAEC bundle and environment mirrors.

    Raises RuntimeError on failure (build must stop).
    """
    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, Any] = {}

    unified = ARTIFACT_UNIFIED
    if not unified.is_dir():
        errors.append(f"missing unified bundle: {_rel(unified)}")

    manifest: dict[str, Any] | None = None
    canonical_shas: dict[str, str] = {}
    if unified.is_dir():
        for name in REQUIRED_ARTIFACTS:
            path = unified / name
            if not path.is_file():
                errors.append(f"UAEC unified missing required file: {name}")
            else:
                canonical_shas[name] = sha256_file(path)
        manifest_path = unified / UAEC_MANIFEST
        if not manifest_path.is_file():
            errors.append(f"UAEC unified missing {UAEC_MANIFEST}")
        else:
            try:
                manifest = load_uaec_manifest()
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"invalid {UAEC_MANIFEST}: {exc}")
            else:
                if manifest.get("schema") != "orae-uaec/v1":
                    errors.append("uaec_manifest schema must be orae-uaec/v1")
                locked = manifest.get("files") or {}
                for name, sha in canonical_shas.items():
                    if locked.get(name) != sha:
                        errors.append(
                            f"uaec_manifest SHA mismatch for {name}: "
                            f"manifest={locked.get(name)!r} live={sha!r}"
                        )
        if COSMOLOGY_BUNDLE in canonical_shas:
            try:
                assert_cosmology_bundle_provenance(bundle_dir=ARTIFACT_PYODIDE)
            except PyodideBundleError as exc:
                errors.append(str(exc))

    checks["unified_files"] = {
        name: _rel(unified / name) if (unified / name).is_file() else None
        for name in (*REQUIRED_ARTIFACTS, UAEC_MANIFEST)
    }

    mirror_report: dict[str, Any] = {}
    if strict_mirrors and canonical_shas:
        from buildlib.dist_layout import ARTIFACT_DESKTOP, ARTIFACT_FRONTEND

        optional_roots = {
            "web": ARTIFACT_FRONTEND,
            "tauri": ARTIFACT_DESKTOP / "frontend" / "dist",
        }
        for env, paths in expected_mirror_paths().items():
            env_checks: list[dict[str, Any]] = []
            if env in optional_roots and not optional_roots[env].is_dir():
                warnings.append(f"{env} mirror skipped — output tree not present")
                mirror_report[env] = {"skipped": True}
                continue
            for path in paths:
                key = path.name
                if path.name == ENGINE_WASM:
                    key = ENGINE_WASM
                expected_sha = canonical_shas.get(key)
                if not path.is_file():
                    errors.append(f"{env} mirror missing: {_rel(path)}")
                    env_checks.append(
                        {"path": _rel(path), "present": False, "sha256_match": False}
                    )
                    continue
                live_sha = sha256_file(path)
                match = expected_sha == live_sha if expected_sha else True
                if not match:
                    errors.append(
                        f"{env} mirror SHA mismatch {_rel(path)}: "
                        f"expected={expected_sha} live={live_sha}"
                    )
                env_checks.append(
                    {"path": _rel(path), "present": True, "sha256": live_sha, "sha256_match": match}
                )
            mirror_report[env] = env_checks
    checks["mirrors"] = mirror_report

    for forbidden in FORBIDDEN_PATHS:
        if forbidden.exists():
            errors.append(f"legacy path must not exist: {_rel(forbidden)}")

    frontend_assets = ROOT / "dist" / "artifacts" / "frontend" / "assets"
    if frontend_assets.is_dir():
        errors.extend(_scan_text_for_forbidden(frontend_assets, max_files=50))

    # Cross-lock: wasm manifest vs aevara state wasm sha
    manifest_path = unified / WASM_MANIFEST if unified.is_dir() else None
    state_path = unified / AEAVARA_STATE if unified.is_dir() else None
    if manifest_path and manifest_path.is_file() and state_path and state_path.is_file():
        manifest_doc = json.loads(manifest_path.read_text(encoding="utf-8"))
        state_doc = json.loads(state_path.read_text(encoding="utf-8"))
        m_sha = manifest_doc.get("wasm_engine_sha256")
        s_sha = state_doc.get("wasm_sha256")
        if m_sha and s_sha and m_sha != s_sha:
            errors.append(
                f"wasmManifest.wasm_engine_sha256 != aevara_state.wasm_sha256 ({m_sha} vs {s_sha})"
            )
        wasm_sha = canonical_shas.get(ENGINE_WASM)
        if wasm_sha and m_sha and wasm_sha != m_sha:
            warnings.append(
                f"engine.wasm SHA != wasmManifest.wasm_engine_sha256 ({wasm_sha} vs {m_sha})"
            )

    report: dict[str, Any] = {
        "schema": SCHEMA,
        "timestamp": _now(),
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
        "uaec_manifest": manifest,
    }

    DEFAULT_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_REPORT_PATH.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    if errors:
        raise RuntimeError(
            "UAEC validation failed:\n" + "\n".join(f"  - {err}" for err in errors)
        )

    print(f"UAEC validation PASS -> {_rel(DEFAULT_REPORT_PATH)}")
    return report


def main() -> int:
    try:
        validate_uaec_export()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
