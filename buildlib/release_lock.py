"""
Release lock authority — single desktop release identity (Phase 5M-2).

Binds frontend export, Tauri embed, WASM generation, and COSMOLOGY transport
witnesses into one signed release.lock.json record.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from buildlib.aevara_state import FREEZE_LOCK_PATH, UTC_POLICY_SIGNATURE, load_aevara_state_lock
from buildlib.constants import ROOT, read_engine_version_constants
from buildlib.dist_layout import (
    ARTIFACT_DESKTOP,
    ARTIFACT_FRONTEND,
    ARTIFACT_PYODIDE,
    ARTIFACT_UNIFIED,
    ARTIFACT_WASM_ENGINE,
)
from buildlib.hash_utils import sha256_bytes, sha256_file
from buildlib.pyodide_bundle import (
    COSMOLOGY_BUNDLE_FILENAME,
    assert_cosmology_bundle_provenance,
    read_cosmology_bundle_provenance,
)
from buildlib.release_provenance import (
    ProvenanceError,
    assert_embed_parity,
    fpr_path,
    read_fpr,
    read_ter,
    ter_path,
    verify_embed_parity,
)
from buildlib.transport_constants_sync import MANIFEST_PATH as TRANSPORT_MANIFEST_PATH
from buildlib.uaec import AEAVARA_STATE, ARTIFACT_PACK, ENGINE_WASM, WASM_MANIFEST

RELEASE_LOCK_SCHEMA = "orae-release-lock/v1"
RELEASE_LOCK_FILENAME = "release.lock.json"
SIGNATURE_PREFIX = "ORAE-RELEASE-LOCK-SIGNATURE-V1:"

_SIGNATURE_EXCLUDE = frozenset({"release_id", "release_lock_signature"})
_METADATA_EXCLUDE = frozenset({"build_timestamp", "build_command"})


class ReleaseLockError(RuntimeError):
    """Hard failure — release lock invalid or witness chain inconsistent."""


def release_lock_path(*, desktop_dir: Path | None = None) -> Path:
    return (desktop_dir or ARTIFACT_DESKTOP) / RELEASE_LOCK_FILENAME


def resolve_git_commit() -> str:
    try:
        return (
            subprocess.check_output(
                ["git", "rev-parse", "HEAD"],
                cwd=ROOT,
                stderr=subprocess.DEVNULL,
                text=True,
            )
            .strip()
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ReleaseLockError(f"missing JSON witness: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _load_transport_manifest() -> dict[str, Any]:
    if not TRANSPORT_MANIFEST_PATH.is_file():
        raise ReleaseLockError(f"missing transport constants manifest: {TRANSPORT_MANIFEST_PATH}")
    return _read_json(TRANSPORT_MANIFEST_PATH)


def _mayan_epoch_unix_ms(manifest: dict[str, Any]) -> int:
    try:
        return int(manifest["constants"]["MAYAN_EPOCH_UNIX_MS"]["value"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ReleaseLockError("transport manifest missing MAYAN_EPOCH_UNIX_MS") from exc


def _collect_wasm_section() -> dict[str, Any]:
    if not ARTIFACT_WASM_ENGINE.is_file():
        raise ReleaseLockError(f"missing canonical WASM: {ARTIFACT_WASM_ENGINE}")

    freeze_lock = _read_json(FREEZE_LOCK_PATH)
    aevara_state = load_aevara_state_lock()
    constants = read_engine_version_constants()
    unified = ARTIFACT_UNIFIED

    manifest_path = unified / WASM_MANIFEST
    artifact_pack_path = unified / ARTIFACT_PACK
    if not manifest_path.is_file() or not artifact_pack_path.is_file():
        raise ReleaseLockError("UAEC unified bundle missing wasmManifest or artifact_pack")

    engine_sha256 = sha256_file(ARTIFACT_WASM_ENGINE)
    wasm_manifest_sha256 = sha256_file(manifest_path)
    aevara_state_sha256 = sha256_file(unified / AEAVARA_STATE)
    artifact_pack_sha256 = sha256_file(artifact_pack_path)

    return {
        "engine_sha256": engine_sha256,
        "engine_version": str(constants.get("wasm_engine_version") or "unknown"),
        "utc_policy_signature": str(aevara_state.get("utc_policy_signature") or UTC_POLICY_SIGNATURE),
        "mayan_epoch_unix_ms": _mayan_epoch_unix_ms(_load_transport_manifest()),
        "aevara_state_sha256": aevara_state_sha256,
        "wasmManifest_sha256": wasm_manifest_sha256,
        "artifact_pack_sha256": artifact_pack_sha256,
        "_freeze_lock_wasm_sha256": str(freeze_lock.get("wasm_artifact_sha256") or ""),
        "_aevara_state_wasm_sha256": str(aevara_state.get("wasm_sha256") or ""),
    }


def _collect_cosmology_section() -> dict[str, Any]:
    bundle_path = ARTIFACT_UNIFIED / COSMOLOGY_BUNDLE_FILENAME
    if not bundle_path.is_file():
        raise ReleaseLockError("UAEC unified bundle missing cosmology_bundle.zip")

    assert_cosmology_bundle_provenance(bundle_dir=ARTIFACT_PYODIDE)
    provenance = read_cosmology_bundle_provenance(bundle_dir=ARTIFACT_PYODIDE)
    bundle_sha256 = sha256_file(bundle_path)
    if provenance.get("bundle_sha256") != bundle_sha256:
        raise ReleaseLockError(
            "cosmology bundle SHA mismatch between unified bundle and provenance witness"
        )

    return {
        "bundle_sha256": bundle_sha256,
        "bundle_file": COSMOLOGY_BUNDLE_FILENAME,
        "provenance_schema": provenance.get("schema"),
        "module_count": provenance.get("module_count"),
    }


def _collect_frontend_section(*, dist_dir: Path) -> dict[str, Any]:
    fpr = read_fpr(dist_dir=dist_dir)
    return {
        "dist_tree_sha256": fpr["dist_tree_sha256"],
        "index_html_sha256": fpr["index_html_sha256"],
        "entry_bundle": fpr["entry_bundle"],
        "entry_bundle_sha256": fpr["entry_bundle_sha256"],
    }


def _collect_tauri_section(*, exe_path: Path, cargo_release_dir: Path) -> dict[str, Any]:
    ter = read_ter(cargo_release_dir=cargo_release_dir)
    return {
        "cargo_binary_sha256": sha256_file(exe_path),
        "embedded_entry_bundle": ter["embedded_entry_bundle"],
        "embedded_frontend_tree_sha256": ter["frontend_provenance_dist_tree_sha256"],
    }


def _compute_parity(
    *,
    dist_dir: Path,
    exe_path: Path,
    ter_file: Path,
    wasm: dict[str, Any],
    cosmology: dict[str, Any],
) -> dict[str, bool]:
    embed_errors = verify_embed_parity(dist_dir=dist_dir, exe_path=exe_path, ter_file=ter_file)
    exe_embed_matches_frontend_export = len(embed_errors) == 0

    frontend_wasm = dist_dir / "assets" / "wasm" / ENGINE_WASM
    frontend_wasm_sha = sha256_file(frontend_wasm) if frontend_wasm.is_file() else None
    canonical_wasm = wasm["engine_sha256"]
    freeze_wasm = wasm["_freeze_lock_wasm_sha256"]
    aevara_wasm = wasm["_aevara_state_wasm_sha256"]
    frontend_wasm_matches_canonical = (
        frontend_wasm_sha == canonical_wasm
        and canonical_wasm == freeze_wasm
        and canonical_wasm == aevara_wasm
    )

    manifest_doc = _read_json(ARTIFACT_UNIFIED / WASM_MANIFEST)
    state_doc = load_aevara_state_lock()
    manifests_aligned = (
        manifest_doc.get("wasm_engine_sha256") == state_doc.get("wasm_sha256") == canonical_wasm
    )

    frontend_bundle = dist_dir / "artifacts" / "pyodide" / COSMOLOGY_BUNDLE_FILENAME
    frontend_bundle_sha = sha256_file(frontend_bundle) if frontend_bundle.is_file() else None
    frontend_cosmology_bundle_matches_canonical = (
        frontend_bundle_sha == cosmology["bundle_sha256"]
    )

    return {
        "exe_embed_matches_frontend_export": exe_embed_matches_frontend_export,
        "frontend_wasm_matches_canonical": frontend_wasm_matches_canonical,
        "frontend_cosmology_bundle_matches_canonical": frontend_cosmology_bundle_matches_canonical,
        "manifests_aligned": manifests_aligned,
    }


def _strip_internal_fields(section: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in section.items() if not key.startswith("_")}


def release_id_payload(record: dict[str, Any]) -> dict[str, Any]:
    """Deterministic identity tuple — timestamps excluded."""
    return {
        "git_commit": record["source"]["git_commit"],
        "dist_tree_sha256": record["frontend"]["dist_tree_sha256"],
        "entry_bundle_sha256": record["frontend"]["entry_bundle_sha256"],
        "cargo_binary_sha256": record["tauri"]["cargo_binary_sha256"],
        "freeze_lock_sha256": record["freeze_lock_sha256"],
        "engine_sha256": record["wasm"]["engine_sha256"],
        "cosmology_bundle_sha256": record["cosmology"]["bundle_sha256"],
    }


def compute_release_id(record: dict[str, Any]) -> str:
    payload = release_id_payload(record)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(canonical)


def signature_payload(record: dict[str, Any]) -> dict[str, Any]:
    def _scrub(value: Any) -> Any:
        if isinstance(value, dict):
            return {
                key: _scrub(item)
                for key, item in value.items()
                if key not in _SIGNATURE_EXCLUDE and key not in _METADATA_EXCLUDE
            }
        return value

    scrubbed = _scrub(record)
    if isinstance(scrubbed.get("source"), dict):
        scrubbed["source"] = {
            key: value
            for key, value in scrubbed["source"].items()
            if key not in _METADATA_EXCLUDE
        }
    return scrubbed


def sign_release_lock(record: dict[str, Any]) -> str:
    canonical = json.dumps(signature_payload(record), sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
    return f"{SIGNATURE_PREFIX}{sha256_bytes(canonical)}"


def verify_release_lock_signature(record: dict[str, Any]) -> bool:
    signature = record.get("release_lock_signature")
    if not isinstance(signature, str):
        return False
    return signature.strip() == sign_release_lock(record)


def assemble_release_lock(
    *,
    exe_path: Path,
    dist_dir: Path | None = None,
    cargo_release_dir: Path | None = None,
    desktop_dir: Path | None = None,
    build_command: str = "poetry run python scripts/build/build_project.py",
) -> Path:
    """Assemble release.lock.json after FPR/TER witnesses exist and parity holds."""
    dist = (dist_dir or ARTIFACT_FRONTEND).resolve()
    cargo_release = (cargo_release_dir or exe_path.parent).resolve()
    desktop = (desktop_dir or ARTIFACT_DESKTOP).resolve()
    ter_file = ter_path(cargo_release)

    if not fpr_path(dist).is_file():
        raise ReleaseLockError(f"FPR missing: {fpr_path(dist)}")
    if not ter_file.is_file():
        raise ReleaseLockError(f"TER missing: {ter_file}")

    assert_embed_parity(dist_dir=dist, exe_path=exe_path, ter_file=ter_file)

    transport_manifest = _load_transport_manifest()
    wasm = _collect_wasm_section()
    cosmology = _collect_cosmology_section()
    frontend = _collect_frontend_section(dist_dir=dist)
    tauri = _collect_tauri_section(exe_path=exe_path, cargo_release_dir=cargo_release)
    parity = _compute_parity(
        dist_dir=dist,
        exe_path=exe_path,
        ter_file=ter_file,
        wasm=wasm,
        cosmology=cosmology,
    )

    if not all(parity.values()):
        failed = [name for name, ok in parity.items() if not ok]
        raise ReleaseLockError(f"release parity failed: {', '.join(failed)}")

    record: dict[str, Any] = {
        "schema": RELEASE_LOCK_SCHEMA,
        "source": {
            "git_commit": resolve_git_commit(),
            "build_timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "build_command": build_command,
        },
        "cosmology_constants_sha256": str(transport_manifest.get("source_sha256") or ""),
        "freeze_lock_sha256": sha256_file(FREEZE_LOCK_PATH),
        "wasm": _strip_internal_fields(wasm),
        "cosmology": cosmology,
        "frontend": frontend,
        "tauri": tauri,
        "parity": parity,
    }

    record["release_id"] = compute_release_id(record)
    record["release_lock_signature"] = sign_release_lock(record)

    out = release_lock_path(desktop_dir=desktop)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    frontend_lock = ARTIFACT_FRONTEND / "assets" / RELEASE_LOCK_FILENAME
    frontend_lock.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out, frontend_lock)

    # Keep embedded desktop frontend in sync with canonical export (validate_artifacts).
    desktop_frontend_lock = desktop / "frontend" / "dist" / "assets" / RELEASE_LOCK_FILENAME
    if (desktop / "frontend" / "dist").is_dir():
        desktop_frontend_lock.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out, desktop_frontend_lock)

    return out


def validate_release_lock_for_launch(
    lock_path: Path,
    *,
    exe_path: Path,
) -> list[str]:
    """Launcher-time validation — self-contained, no repository witnesses required."""
    errors: list[str] = []

    if not lock_path.is_file():
        return [f"release lock missing: {lock_path}"]

    if not exe_path.is_file():
        return [f"executable missing: {exe_path}"]

    try:
        record = _read_json(lock_path)
    except json.JSONDecodeError as exc:
        return [f"invalid release lock JSON: {exc}"]
    except ReleaseLockError as exc:
        return [str(exc)]

    if record.get("schema") != RELEASE_LOCK_SCHEMA:
        errors.append(f"schema must be {RELEASE_LOCK_SCHEMA}")

    expected_id = compute_release_id(record)
    if record.get("release_id") != expected_id:
        errors.append(f"release_id mismatch ({record.get('release_id')} != {expected_id})")

    if not verify_release_lock_signature(record):
        errors.append("release_lock_signature invalid")

    parity = record.get("parity") or {}
    for flag in (
        "exe_embed_matches_frontend_export",
        "frontend_wasm_matches_canonical",
        "frontend_cosmology_bundle_matches_canonical",
        "manifests_aligned",
    ):
        if parity.get(flag) is not True:
            errors.append(f"parity.{flag} is not true")

    locked_exe_sha = (record.get("tauri") or {}).get("cargo_binary_sha256")
    live_exe_sha = sha256_file(exe_path)
    if not locked_exe_sha:
        errors.append("release lock missing tauri.cargo_binary_sha256")
    elif locked_exe_sha != live_exe_sha:
        errors.append(
            f"executable SHA mismatch: lock={locked_exe_sha} live={live_exe_sha}"
        )

    return errors


def assert_release_lock_for_launch(lock_path: Path, *, exe_path: Path) -> None:
    errors = validate_release_lock_for_launch(lock_path, exe_path=exe_path)
    if errors:
        raise ReleaseLockError("release lock launch verification failed:\n  " + "\n  ".join(errors))


def validate_release_lock(
    path: Path | None = None,
    *,
    exe_path: Path | None = None,
    dist_dir: Path | None = None,
) -> list[str]:
    """Return validation errors; empty list means the lock is authoritative."""
    target = path or release_lock_path()
    errors: list[str] = []

    if not target.is_file():
        return [f"release lock missing: {target}"]

    try:
        record = _read_json(target)
    except json.JSONDecodeError as exc:
        return [f"invalid release lock JSON: {exc}"]

    if record.get("schema") != RELEASE_LOCK_SCHEMA:
        errors.append(f"schema must be {RELEASE_LOCK_SCHEMA}")

    expected_id = compute_release_id(record)
    if record.get("release_id") != expected_id:
        errors.append(f"release_id mismatch ({record.get('release_id')} != {expected_id})")

    if not verify_release_lock_signature(record):
        errors.append("release_lock_signature invalid")

    parity = record.get("parity") or {}
    for flag in (
        "exe_embed_matches_frontend_export",
        "frontend_wasm_matches_canonical",
        "frontend_cosmology_bundle_matches_canonical",
        "manifests_aligned",
    ):
        if parity.get(flag) is not True:
            errors.append(f"parity.{flag} is not true")

    dist = (dist_dir or ARTIFACT_FRONTEND).resolve()
    exe = exe_path
    if exe is None:
        errors.append("validate_release_lock requires exe_path for live witness checks")
        return errors

    ter_file = ter_path(exe.parent)
    errors.extend(verify_embed_parity(dist_dir=dist, exe_path=exe, ter_file=ter_file))

    try:
        live_wasm = _collect_wasm_section()
        live_cosmology = _collect_cosmology_section()
        live_frontend = _collect_frontend_section(dist_dir=dist)
        live_tauri = _collect_tauri_section(exe_path=exe, cargo_release_dir=exe.parent)
    except (ReleaseLockError, ProvenanceError) as exc:
        errors.append(str(exc))
        return errors

    for section_name, live in (
        ("wasm", _strip_internal_fields(live_wasm)),
        ("cosmology", live_cosmology),
        ("frontend", live_frontend),
        ("tauri", live_tauri),
    ):
        locked = record.get(section_name) or {}
        for key, value in live.items():
            if locked.get(key) != value:
                errors.append(f"{section_name}.{key} drift: lock={locked.get(key)!r} live={value!r}")

    if record.get("freeze_lock_sha256") != sha256_file(FREEZE_LOCK_PATH):
        errors.append("freeze_lock_sha256 drift")

    transport_manifest = _load_transport_manifest()
    if record.get("cosmology_constants_sha256") != transport_manifest.get("source_sha256"):
        errors.append("cosmology_constants_sha256 drift")

    if record.get("source", {}).get("git_commit") != resolve_git_commit():
        errors.append("git_commit drift (repository HEAD changed since lock was written)")

    return errors


def assert_release_lock(
    path: Path | None = None,
    *,
    exe_path: Path | None = None,
    dist_dir: Path | None = None,
) -> None:
    errors = validate_release_lock(path, exe_path=exe_path, dist_dir=dist_dir)
    if errors:
        raise ReleaseLockError("release lock validation failed:\n  " + "\n  ".join(errors))
