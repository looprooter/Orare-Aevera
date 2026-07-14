"""Create Release Snapshots from certified BUILD_GRAPH outputs (REL-2A.5).

Recorder of truth — not a creator of artifacts.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from buildlib.constants import product_release_version, read_engine_version_constants
from buildlib.pyodide_bundle import PROVENANCE_FILENAME
from buildlib.release_lock import RELEASE_LOCK_FILENAME
from buildlib.release_provenance import FPR_FILENAME, TER_FILENAME
from buildlib.uaec import UAEC_MANIFEST
from releng.common.hashing import sha256_file
from releng.common.snapshot import SNAPSHOT_SCHEMA, load_snapshot


class SnapshotterError(Exception):
    """Fail-closed snapshot creation error."""


@dataclass(frozen=True)
class SnapshotterPaths:
    """Injectable path set for production and tests."""

    root: Path
    wasm_engine: Path
    cosmology_bundle: Path
    cosmology_provenance: Path
    uaec_manifest: Path
    unified_dir: Path
    runtime_bundle_manifest: Path
    runtime_bundle_dir: Path
    frontend_dir: Path
    frontend_provenance: Path
    desktop_dir: Path
    desktop_exe: Path
    release_lock: Path
    ter_path: Path
    runtime_certification: Path
    snapshots_root: Path


@dataclass(frozen=True)
class SnapshotterResult:
    snapshot_id: str
    manifest_path: Path
    manifest: Mapping[str, Any]


def default_paths(*, root: Path | None = None) -> SnapshotterPaths:
    from buildlib.constants import ROOT
    from buildlib.platform_artifacts import (
        legacy_windows_desktop_shell,
        windows_desktop_shell_path,
    )

    base = root if root is not None else ROOT
    artifacts = base / "dist" / "artifacts"
    pyodide = artifacts / "pyodide"
    frontend = artifacts / "frontend"
    desktop = artifacts / "desktop"
    rb = base / "dist" / "runtime_bundle"

    platform_exe = windows_desktop_shell_path(root=base)
    legacy_exe = legacy_windows_desktop_shell(root=base)
    desktop_exe = platform_exe if platform_exe.is_file() else legacy_exe

    return SnapshotterPaths(
        root=base,
        wasm_engine=artifacts / "wasm" / "engine.wasm",
        cosmology_bundle=pyodide / "cosmology_bundle.zip",
        cosmology_provenance=pyodide / PROVENANCE_FILENAME,
        uaec_manifest=artifacts / "unified" / UAEC_MANIFEST,
        unified_dir=artifacts / "unified",
        runtime_bundle_manifest=rb / "manifest.json",
        runtime_bundle_dir=rb,
        frontend_dir=frontend,
        frontend_provenance=frontend / FPR_FILENAME,
        desktop_dir=desktop,
        desktop_exe=desktop_exe,
        release_lock=desktop / RELEASE_LOCK_FILENAME,
        ter_path=base / "tauri" / "src-tauri" / "target" / "release" / TER_FILENAME,
        runtime_certification=(
            base / "dist" / "runtime_certification" / "runtime_certification.json"
        ),
        snapshots_root=base / "dist" / "release" / "snapshots",
    )


def create_snapshot_id(
    source_commit: str,
    product_version: str,
    artifact_digests: Mapping[str, str],
) -> str:
    """Deterministic snapshot identity from commit, version, and ordered digests."""
    lines = [str(source_commit).strip(), str(product_version).strip()]
    for role in sorted(artifact_digests):
        lines.append(f"{role}:{str(artifact_digests[role]).strip().lower()}")
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def resolve_source_commit(*, root: Path | None = None) -> str:
    from buildlib.constants import ROOT

    cwd = root if root is not None else ROOT
    try:
        return (
            subprocess.check_output(
                ["git", "rev-parse", "HEAD"],
                cwd=cwd,
                stderr=subprocess.DEVNULL,
                text=True,
            )
            .strip()
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SnapshotterError(
            "Cannot resolve source_commit (git rev-parse HEAD failed). "
            "Snapshot creation requires a git repository."
        ) from exc


def hash_artifact(path: Path) -> str:
    if not path.is_file():
        raise SnapshotterError(f"Required artifact missing:\n{path}")
    return sha256_file(path)


def validate_runtime_certification(
    cert_path: Path,
    *,
    require_certified: bool = True,
    paths: SnapshotterPaths | None = None,
) -> dict[str, Any]:
    if not cert_path.is_file():
        raise SnapshotterError(
            f"Runtime certification missing:\n{cert_path}\n"
            "Certified snapshots require Runtime certification PASS."
        )
    try:
        raw = json.loads(cert_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SnapshotterError(f"Runtime certification JSON invalid: {exc}") from exc
    if not isinstance(raw, dict):
        raise SnapshotterError("Runtime certification root must be an object")

    status = str(raw.get("status") or raw.get("certification_status") or "").strip()
    if not status:
        raise SnapshotterError(
            f"Runtime certification missing status field: {cert_path}"
        )
    if require_certified and status.upper() != "PASS":
        raise SnapshotterError(
            f"Runtime certification status must be PASS for certified snapshots; "
            f"got {status!r}"
        )
    ref_root = paths.root if paths is not None else None
    return {
        "path": _path_ref(cert_path, root=ref_root),
        "status": status.upper(),
    }


def collect_artifacts(paths: SnapshotterPaths) -> dict[str, dict[str, Any]]:
    """Collect required (+ optional) artifact pins. Fail closed on required misses."""
    artifacts: dict[str, dict[str, Any]] = {}
    root = paths.root

    artifacts["calendar_wasm"] = {
        "path": _path_ref(paths.wasm_engine, root=root),
        "sha256": hash_artifact(paths.wasm_engine),
    }

    artifacts["cosmology_bundle"] = {
        "path": _path_ref(paths.cosmology_bundle, root=root),
        "sha256": hash_artifact(paths.cosmology_bundle),
    }

    if not paths.unified_dir.is_dir():
        raise SnapshotterError(f"Required artifact missing:\n{paths.unified_dir}")
    artifacts["uaec"] = {
        "path": _path_ref(paths.unified_dir, root=root).rstrip("/") + "/",
        "manifest_path": _path_ref(paths.uaec_manifest, root=root),
        "manifest_sha256": hash_artifact(paths.uaec_manifest),
    }

    if not paths.runtime_bundle_dir.is_dir():
        raise SnapshotterError(
            f"Required artifact missing:\n{paths.runtime_bundle_dir}"
        )
    artifacts["runtime_bundle"] = {
        "path": _path_ref(paths.runtime_bundle_dir, root=root).rstrip("/") + "/",
        "manifest_path": _path_ref(paths.runtime_bundle_manifest, root=root),
        "manifest_sha256": hash_artifact(paths.runtime_bundle_manifest),
    }

    if paths.frontend_provenance.is_file():
        entry = _frontend_entry_artifact(paths)
        if entry is not None:
            artifacts["frontend"] = entry
        artifacts["frontend_provenance_file"] = {
            "path": _path_ref(paths.frontend_provenance, root=root),
            "sha256": sha256_file(paths.frontend_provenance),
            "optional": True,
        }

    platform_artifacts = _collect_platform_artifacts(paths)
    if platform_artifacts:
        artifacts["platform_artifacts"] = platform_artifacts

    # Legacy compatibility mirror (Windows only). Prefer platforms/windows path.
    windows_shell = None
    if platform_artifacts:
        windows_shell = platform_artifacts.get("windows", {}).get("desktop_shell")
    if (
        windows_shell is None
        and paths.desktop_exe.is_file()
        and (
            paths.desktop_exe.suffix.lower() == ".exe"
            or _looks_like_windows_pe(paths.desktop_exe)
        )
    ):
        windows_shell = {
            "path": _path_ref(paths.desktop_exe, root=root),
            "sha256": sha256_file(paths.desktop_exe),
            "platform": "windows",
            "architecture": "x86_64",
            "kind": "desktop_shell",
            "optional": True,
        }
    if windows_shell is not None:
        artifacts["desktop_shell"] = {
            "path": windows_shell["path"],
            "sha256": windows_shell["sha256"],
            "optional": True,
        }

    return artifacts


def _collect_platform_artifacts(paths: SnapshotterPaths) -> dict[str, dict[str, Any]]:
    """Pin BUILD_GRAPH platform adapters when present on disk."""
    root = paths.root
    platforms_root = root / "dist" / "artifacts" / "platforms"
    nested: dict[str, dict[str, Any]] = {}

    windows_exe = platforms_root / "windows" / "desktop_shell" / "OraeAevara.exe"
    legacy_exe = root / "dist" / "artifacts" / "desktop" / "tauri" / "OraeAevara.exe"
    if not windows_exe.is_file() and legacy_exe.is_file():
        windows_exe = legacy_exe
    if (
        not windows_exe.is_file()
        and paths.desktop_exe.is_file()
        and (
            paths.desktop_exe.suffix.lower() == ".exe"
            or _looks_like_windows_pe(paths.desktop_exe)
        )
    ):
        windows_exe = paths.desktop_exe
    if windows_exe.is_file():
        nested.setdefault("windows", {})["desktop_shell"] = {
            "path": _path_ref(windows_exe, root=root),
            "sha256": sha256_file(windows_exe),
            "platform": "windows",
            "architecture": "x86_64",
            "kind": "desktop_shell",
            "builder": {
                "name": "emit_platform_artifacts",
                "module": "buildlib.platform_artifacts",
            },
            "provenance_ref": _path_ref(
                windows_exe.parent / "platform_artifact_provenance.json",
                root=root,
            )
            if (windows_exe.parent / "platform_artifact_provenance.json").is_file()
            else _path_ref(paths.release_lock, root=root),
            "optional": True,
        }

    linux_bin = platforms_root / "linux" / "desktop_shell" / "OraeAevara"
    if not linux_bin.is_file() and paths.desktop_exe.is_file():
        if (
            paths.desktop_exe.suffix.lower() != ".exe"
            and not _looks_like_windows_pe(paths.desktop_exe)
            and _looks_like_linux_shell(paths.desktop_exe)
        ):
            linux_bin = paths.desktop_exe
    if linux_bin.is_file():
        linux_entry: dict[str, Any] = {
            "path": _path_ref(linux_bin, root=root),
            "sha256": sha256_file(linux_bin),
            "platform": "linux",
            "architecture": "x86_64",
            "kind": "desktop_shell",
            "builder": {
                "name": "emit_platform_artifacts",
                "module": "buildlib.platform_artifacts",
            },
            "optional": True,
        }
        linux_prov = (
            platforms_root / "linux" / "desktop_shell" / "platform_artifact_provenance.json"
        )
        if linux_prov.is_file():
            linux_entry["provenance_ref"] = _path_ref(linux_prov, root=root)
        elif (linux_bin.parent / "platform_artifact_provenance.json").is_file():
            linux_entry["provenance_ref"] = _path_ref(
                linux_bin.parent / "platform_artifact_provenance.json",
                root=root,
            )
        nested.setdefault("linux", {})["desktop_shell"] = linux_entry

    macos_app = platforms_root / "macos" / "application_bundle" / "OraeAevara.app"
    macos_manifest = (
        platforms_root / "macos" / "application_bundle" / "bundle_manifest.json"
    )
    if macos_app.is_dir():
        entry: dict[str, Any] = {
            "path": _path_ref(macos_app, root=root).rstrip("/") + "/",
            "platform": "macos",
            "architecture": "universal",
            "kind": "application_bundle",
            "builder": {
                "name": "emit_platform_artifacts",
                "module": "buildlib.platform_artifacts",
            },
            "optional": True,
        }
        if macos_manifest.is_file():
            entry["manifest_path"] = _path_ref(macos_manifest, root=root)
            entry["manifest_sha256"] = sha256_file(macos_manifest)
        else:
            raise SnapshotterError(
                f"macOS application_bundle present without bundle_manifest.json:\n"
                f"{macos_manifest}"
            )
        prov = (
            platforms_root
            / "macos"
            / "application_bundle"
            / "platform_artifact_provenance.json"
        )
        if prov.is_file():
            entry["provenance_ref"] = _path_ref(prov, root=root)
        nested.setdefault("macos", {})["application_bundle"] = entry

    from buildlib.platform_mobile import collect_mobile_platform_entries

    for platform, kinds in collect_mobile_platform_entries(root=root).items():
        nested.setdefault(platform, {}).update(kinds)

    return nested


def _looks_like_windows_pe(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            return handle.read(2) == b"MZ"
    except OSError:
        return False


def _looks_like_linux_shell(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            magic = handle.read(4)
    except OSError:
        return False
    return magic[:4] == b"\x7fELF" or magic[:2] == b"#!"


def collect_witnesses(paths: SnapshotterPaths) -> dict[str, dict[str, Any]]:
    """Reference existing witnesses only — never rewrite."""
    witnesses: dict[str, dict[str, Any]] = {}
    root = paths.root

    required_files = {
        "cosmology_bundle_provenance": paths.cosmology_provenance,
        "uaec_manifest": paths.uaec_manifest,
        "runtime_bundle_manifest": paths.runtime_bundle_manifest,
    }
    for role, path in required_files.items():
        if not path.is_file():
            raise SnapshotterError(f"Required witness missing: {path}")
        witnesses[role] = {
            "path": _path_ref(path, root=root),
            "sha256": sha256_file(path),
        }

    optional_files = {
        "frontend_provenance": paths.frontend_provenance,
        "release_lock": paths.release_lock,
        "tauri_embed": paths.ter_path,
    }
    for role, path in optional_files.items():
        if path.is_file():
            witnesses[role] = {
                "path": _path_ref(path, root=root),
                "sha256": sha256_file(path),
            }

    return witnesses


def create_snapshot(
    *,
    require_certified: bool = True,
    write_readme: bool = True,
    paths: SnapshotterPaths | None = None,
    source_commit: str | None = None,
    product_version: str | None = None,
    created_at_utc: str | None = None,
    verify_with_reader: bool = True,
) -> SnapshotterResult:
    """
    Artifact Gate inputs → immutable snapshot_manifest.json.

    Never calls build_project.py or modifies artifacts/witnesses.
    """
    cfg = paths if paths is not None else default_paths()
    commit = (
        source_commit
        if source_commit is not None
        else resolve_source_commit(root=cfg.root)
    )
    version = product_version if product_version is not None else _product_version()
    timestamp = created_at_utc or datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )

    runtime_cert = validate_runtime_certification(
        cfg.runtime_certification,
        require_certified=require_certified,
        paths=cfg,
    )
    core_artifacts = collect_artifacts(cfg)
    witnesses = collect_witnesses(cfg)
    architecture = _architecture_lineage(cfg)

    digest_map = _digest_map_for_id(core_artifacts)
    snapshot_id = create_snapshot_id(commit, version, digest_map)

    manifest: dict[str, Any] = {
        "schema": SNAPSHOT_SCHEMA,
        "snapshot_id": snapshot_id,
        "product": {
            "name": "Orae Aevara",
            "version": version,
        },
        "source_commit": commit,
        "created_at_utc": timestamp,
        "architecture": architecture,
        "artifact_build": {
            "builder": "BUILD_GRAPH",
            "reference": "docs/development/BUILD_GRAPH.md",
            "command": "poetry run python scripts/build/build_project.py",
        },
        "core_artifacts": core_artifacts,
        "witnesses": witnesses,
        "runtime_certification": {
            "path": runtime_cert["path"],
            "status": runtime_cert["status"],
        },
    }

    out_dir = cfg.snapshots_root / snapshot_id
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "snapshot_manifest.json"

    if manifest_path.is_file():
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        if existing.get("snapshot_id") == snapshot_id:
            if verify_with_reader:
                load_snapshot(
                    snapshot_id,
                    require_certified=require_certified,
                    manifest_path=manifest_path,
                )
            return SnapshotterResult(
                snapshot_id=snapshot_id,
                manifest_path=manifest_path.resolve(),
                manifest=existing,
            )
        raise SnapshotterError(
            f"Snapshot path exists with unexpected content: {manifest_path}"
        )

    write_snapshot_manifest(manifest, manifest_path)

    if write_readme:
        (out_dir / "README.md").write_text(
            (
                f"# Release Snapshot `{snapshot_id}`\n\n"
                "Authoritative file: `snapshot_manifest.json`.\n\n"
                "This directory records a frozen certified artifact state for "
                "REL-2 packaging. It does not contain science artifacts.\n"
            ),
            encoding="utf-8",
        )

    if verify_with_reader:
        load_snapshot(
            snapshot_id,
            require_certified=require_certified,
            manifest_path=manifest_path,
        )

    return SnapshotterResult(
        snapshot_id=snapshot_id,
        manifest_path=manifest_path.resolve(),
        manifest=manifest,
    )


def write_snapshot_manifest(manifest: Mapping[str, Any], destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(dict(manifest), indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    return destination


def _product_version() -> str:
    constants = read_engine_version_constants()
    version = constants.get("product_release_version")
    if version:
        return str(version)
    return product_release_version()


def _architecture_lineage(paths: SnapshotterPaths) -> dict[str, str]:
    runtime_ver = "1.0"
    cert_path = paths.runtime_certification
    if cert_path.is_file():
        try:
            raw = json.loads(cert_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                runtime_ver = str(
                    raw.get("runtime_version")
                    or raw.get("runtime_architecture_version")
                    or runtime_ver
                )
        except json.JSONDecodeError:
            pass

    cosmology = "frozen"
    if paths.cosmology_provenance.is_file():
        try:
            prov = json.loads(paths.cosmology_provenance.read_text(encoding="utf-8"))
            if isinstance(prov, dict):
                cosmology = str(
                    prov.get("lineage")
                    or prov.get("cosmology_lineage")
                    or prov.get("bundle_id")
                    or cosmology
                )
        except json.JSONDecodeError:
            pass

    return {
        "runtime": runtime_ver,
        "calendar": "1.0",
        "cosmology": cosmology,
    }


def _frontend_entry_artifact(paths: SnapshotterPaths) -> dict[str, Any] | None:
    try:
        fpr = json.loads(paths.frontend_provenance.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(fpr, dict):
        return None
    entry_name = fpr.get("entry_bundle") or fpr.get("entry_bundle_filename")
    entry_sha = fpr.get("entry_bundle_sha256")
    if not entry_name or not entry_sha:
        return None
    candidates = list(paths.frontend_dir.rglob(str(entry_name)))
    if len(candidates) == 1 and candidates[0].is_file():
        live = sha256_file(candidates[0])
        if live != str(entry_sha).lower():
            raise SnapshotterError(
                f"Frontend entry digest mismatch for {candidates[0]}\n"
                f"FPR:  {entry_sha}\n"
                f"live: {live}"
            )
        return {
            "path": _path_ref(candidates[0], root=paths.root),
            "sha256": live,
            "optional": True,
        }
    return None


def _digest_map_for_id(
    core_artifacts: Mapping[str, Mapping[str, Any]],
) -> dict[str, str]:
    digests: dict[str, str] = {}
    for role, entry in core_artifacts.items():
        if role == "platform_artifacts":
            if not isinstance(entry, Mapping):
                continue
            for platform, kinds in entry.items():
                if not isinstance(kinds, Mapping):
                    continue
                for kind, kind_entry in kinds.items():
                    if not isinstance(kind_entry, Mapping):
                        continue
                    key = f"{platform}.{kind}"
                    if kind_entry.get("sha256"):
                        digests[key] = str(kind_entry["sha256"])
                    elif kind_entry.get("manifest_sha256"):
                        digests[key] = str(kind_entry["manifest_sha256"])
            continue
        if entry.get("sha256"):
            digests[role] = str(entry["sha256"])
        elif entry.get("manifest_sha256"):
            digests[role] = str(entry["manifest_sha256"])
    if not digests:
        raise SnapshotterError("No artifact digests available for snapshot_id")
    return digests


def _path_ref(path: Path, *, root: Path | None = None) -> str:
    """Repo-relative when under real ROOT; absolute for alternate test roots."""
    from buildlib.constants import ROOT

    resolved = path.resolve()
    base = (root if root is not None else ROOT).resolve()
    real_root = ROOT.resolve()
    if base != real_root:
        return resolved.as_posix()
    try:
        return resolved.relative_to(real_root).as_posix()
    except ValueError:
        return resolved.as_posix()
