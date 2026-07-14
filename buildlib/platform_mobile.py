"""BUILD_GRAPH mobile platform artifact contract (Phase C).

Android / iOS application_package roles — adapters around one Runtime Bundle.
Scaffolding only: metadata, validation, path contracts.
Does not compile APK/AAB/IPA, sign, or publish.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from buildlib.constants import ROOT
from buildlib.hash_utils import sha256_file
from buildlib.platform_artifacts import (
    BUNDLE_MANIFEST_SCHEMA,
    PLATFORM_ARTIFACT_PROVENANCE_SCHEMA,
    PlatformArtifactError,
    runtime_bundle_digest,
    write_platform_provenance,
)

KIND_APPLICATION_PACKAGE = "application_package"

ROLE_ANDROID_APPLICATION_PACKAGE = "android.application_package"
ROLE_IOS_APPLICATION_PACKAGE = "ios.application_package"

ANDROID_BUILDER = {
    "name": "build_android_release.py",
    "module": "BUILD_GRAPH.platform.android",
    "graph": "BUILD_GRAPH",
}

IOS_BUILDER = {
    "name": "build_ios_release.py",
    "module": "BUILD_GRAPH.platform.ios",
    "graph": "BUILD_GRAPH",
}


class MobilePlatformArtifactError(PlatformArtifactError):
    """Fail-closed mobile platform artifact contract error."""


@dataclass(frozen=True)
class NestedArtifactPin:
    name: str
    path: str
    sha256: str | None = None
    manifest_sha256: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"path": self.path}
        if self.sha256 is not None:
            out["sha256"] = self.sha256
        if self.manifest_sha256 is not None:
            out["manifest_sha256"] = self.manifest_sha256
        return out


@dataclass(frozen=True)
class MobileApplicationPackageRecord:
    """Certified mobile application_package metadata."""

    role: str
    path: str
    platform: str
    architecture: str
    kind: str
    builder: Mapping[str, str]
    provenance_ref: str
    manifest_path: str
    manifest_sha256: str
    artifacts: Mapping[str, NestedArtifactPin]
    runtime_bundle_sha256: str | None = None
    optional: bool = True

    def to_snapshot_entry(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "platform": self.platform,
            "architecture": self.architecture,
            "kind": self.kind,
            "builder": dict(self.builder),
            "provenance_ref": self.provenance_ref,
            "manifest_path": self.manifest_path,
            "manifest_sha256": self.manifest_sha256,
            "artifacts": {name: pin.to_dict() for name, pin in self.artifacts.items()},
            "runtime_bundle_sha256": self.runtime_bundle_sha256,
            "optional": self.optional,
        }


def android_application_package_dir(*, root: Path | None = None) -> Path:
    base = root if root is not None else ROOT
    return base / "dist" / "artifacts" / "platforms" / "android" / "application_package"


def ios_application_package_dir(*, root: Path | None = None) -> Path:
    base = root if root is not None else ROOT
    return base / "dist" / "artifacts" / "platforms" / "ios" / "application_package"


def _repo_rel(path: Path, *, root: Path) -> str:
    """Repo-relative under real ROOT; absolute for alternate/test roots.

    Relative paths must only be emitted for the live repository root so
    releng.common.paths.resolve_repo_path does not remap test trees onto ROOT.
    """
    resolved = path.resolve()
    base = root.resolve()
    real_root = ROOT.resolve()
    if base != real_root:
        return resolved.as_posix()
    try:
        return resolved.relative_to(real_root).as_posix()
    except ValueError:
        return resolved.as_posix()


def validate_android_metadata(entry: Mapping[str, Any]) -> None:
    """Fail closed if Android application_package metadata is malformed."""
    _validate_mobile_common(entry, platform="android", role=ROLE_ANDROID_APPLICATION_PACKAGE)
    artifacts = entry.get("artifacts")
    if not isinstance(artifacts, dict) or not artifacts:
        raise MobilePlatformArtifactError(
            "android.application_package.artifacts must be a non-empty object "
            "(apk and/or aab)."
        )
    allowed = {"apk", "aab"}
    unknown = set(artifacts) - allowed
    if unknown:
        raise MobilePlatformArtifactError(
            f"android.application_package unknown artifact keys: {sorted(unknown)}"
        )
    if not (allowed & set(artifacts)):
        raise MobilePlatformArtifactError(
            "android.application_package requires at least one of: apk, aab"
        )
    for name, pin in artifacts.items():
        _validate_file_pin(pin, label=f"android.artifacts.{name}", require_sha256=True)


def validate_ios_metadata(entry: Mapping[str, Any]) -> None:
    """Fail closed if iOS application_package metadata is malformed."""
    _validate_mobile_common(entry, platform="ios", role=ROLE_IOS_APPLICATION_PACKAGE)
    artifacts = entry.get("artifacts")
    if not isinstance(artifacts, dict) or not artifacts:
        raise MobilePlatformArtifactError(
            "ios.application_package.artifacts must be a non-empty object "
            "(app and/or ipa)."
        )
    allowed = {"app", "ipa"}
    unknown = set(artifacts) - allowed
    if unknown:
        raise MobilePlatformArtifactError(
            f"ios.application_package unknown artifact keys: {sorted(unknown)}"
        )
    if not (allowed & set(artifacts)):
        raise MobilePlatformArtifactError(
            "ios.application_package requires at least one of: app, ipa"
        )
    for name, pin in artifacts.items():
        if name == "app":
            _validate_bundle_pin(pin, label="ios.artifacts.app")
        else:
            _validate_file_pin(pin, label="ios.artifacts.ipa", require_sha256=True)


def _validate_mobile_common(
    entry: Mapping[str, Any], *, platform: str, role: str
) -> None:
    if str(entry.get("platform") or "") != platform:
        raise MobilePlatformArtifactError(
            f"{role} platform must be {platform!r}; got {entry.get('platform')!r}"
        )
    if str(entry.get("kind") or "") != KIND_APPLICATION_PACKAGE:
        raise MobilePlatformArtifactError(
            f"{role} kind must be {KIND_APPLICATION_PACKAGE!r}; got {entry.get('kind')!r}"
        )
    if not str(entry.get("path") or "").strip():
        raise MobilePlatformArtifactError(f"{role}.path required")
    if not str(entry.get("architecture") or "").strip():
        raise MobilePlatformArtifactError(f"{role}.architecture required")
    if not str(entry.get("manifest_path") or "").strip():
        raise MobilePlatformArtifactError(f"{role}.manifest_path required")
    if not str(entry.get("manifest_sha256") or "").strip():
        raise MobilePlatformArtifactError(f"{role}.manifest_sha256 required")
    builder = entry.get("builder")
    if not isinstance(builder, dict) or not builder.get("module"):
        raise MobilePlatformArtifactError(f"{role}.builder.module required")
    if not str(entry.get("provenance_ref") or "").strip():
        raise MobilePlatformArtifactError(f"{role}.provenance_ref required")


def _validate_file_pin(
    pin: Any, *, label: str, require_sha256: bool
) -> None:
    if not isinstance(pin, dict):
        raise MobilePlatformArtifactError(f"{label} must be an object")
    if not str(pin.get("path") or "").strip():
        raise MobilePlatformArtifactError(f"{label}.path required")
    if require_sha256 and not str(pin.get("sha256") or "").strip():
        raise MobilePlatformArtifactError(f"{label}.sha256 required")


def _validate_bundle_pin(pin: Any, *, label: str) -> None:
    if not isinstance(pin, dict):
        raise MobilePlatformArtifactError(f"{label} must be an object")
    if not str(pin.get("path") or "").strip():
        raise MobilePlatformArtifactError(f"{label}.path required")
    if not str(pin.get("manifest_sha256") or pin.get("sha256") or "").strip():
        raise MobilePlatformArtifactError(
            f"{label} requires manifest_sha256 (or sha256 for file)"
        )


def verify_nested_artifact_digests(
    entry: Mapping[str, Any], *, root: Path | None = None
) -> None:
    """Verify nested file digests and package manifest hash on disk."""
    base = (root if root is not None else ROOT).resolve()
    manifest_path = entry.get("manifest_path")
    manifest_sha = entry.get("manifest_sha256")
    if manifest_path and manifest_sha:
        mpath = Path(str(manifest_path))
        if not mpath.is_absolute():
            mpath = base / mpath
        if not mpath.is_file():
            raise MobilePlatformArtifactError(f"bundle_manifest missing: {mpath}")
        actual = sha256_file(mpath)
        if actual != str(manifest_sha).lower():
            raise MobilePlatformArtifactError(
                f"bundle_manifest digest mismatch for {mpath}\n"
                f"expected: {manifest_sha}\nactual: {actual}"
            )

    artifacts = entry.get("artifacts")
    if not isinstance(artifacts, dict):
        return
    for name, pin in artifacts.items():
        if not isinstance(pin, dict):
            continue
        path = Path(str(pin.get("path") or ""))
        if not path.is_absolute():
            path = base / path
        expected = pin.get("sha256")
        if expected and path.is_file():
            actual = sha256_file(path)
            if actual != str(expected).lower():
                raise MobilePlatformArtifactError(
                    f"Nested artifact digest mismatch for {name}: {path}\n"
                    f"expected: {expected}\nactual: {actual}"
                )
        elif expected and not path.exists():
            raise MobilePlatformArtifactError(
                f"Nested artifact missing for {name}: {path}"
            )


def register_android_application_package(
    *,
    root: Path | None = None,
    apk: Path | None = None,
    aab: Path | None = None,
    architecture: str = "arm64",
) -> MobileApplicationPackageRecord:
    """
    Register Android application_package metadata for already-produced files.

    Does not invoke Gradle / Expo / signing. Fail closed if no apk/aab given.
    """
    base = (root if root is not None else ROOT).resolve()
    if apk is None and aab is None:
        raise MobilePlatformArtifactError(
            "Android application_package registration requires apk and/or aab.\n"
            "Phase C scaffolding does not compile APKs."
        )

    pkg_dir = android_application_package_dir(root=base)
    pkg_dir.mkdir(parents=True, exist_ok=True)
    nested: dict[str, NestedArtifactPin] = {}

    if apk is not None:
        dest = pkg_dir / "OraeAevara.apk"
        _stage_file(apk, dest)
        nested["apk"] = NestedArtifactPin(
            name="apk",
            path=_repo_rel(dest, root=base),
            sha256=sha256_file(dest),
        )
    if aab is not None:
        dest = pkg_dir / "OraeAevara.aab"
        _stage_file(aab, dest)
        nested["aab"] = NestedArtifactPin(
            name="aab",
            path=_repo_rel(dest, root=base),
            sha256=sha256_file(dest),
        )

    return _finalize_mobile_package(
        root=base,
        pkg_dir=pkg_dir,
        platform="android",
        role=ROLE_ANDROID_APPLICATION_PACKAGE,
        architecture=architecture,
        builder=ANDROID_BUILDER,
        nested=nested,
    )


def register_ios_application_package(
    *,
    root: Path | None = None,
    app_bundle: Path | None = None,
    ipa: Path | None = None,
    architecture: str = "arm64",
) -> MobileApplicationPackageRecord:
    """
    Register iOS application_package metadata for already-produced files.

    Does not invoke Xcode / signing. Fail closed if no app/ipa given.
    """
    base = (root if root is not None else ROOT).resolve()
    if app_bundle is None and ipa is None:
        raise MobilePlatformArtifactError(
            "iOS application_package registration requires .app and/or .ipa.\n"
            "Phase C scaffolding does not compile iOS packages."
        )

    pkg_dir = ios_application_package_dir(root=base)
    pkg_dir.mkdir(parents=True, exist_ok=True)
    nested: dict[str, NestedArtifactPin] = {}
    app_dest: Path | None = None

    if app_bundle is not None:
        app_dest = pkg_dir / "OraeAevara.app"
        _stage_tree_or_fail(app_bundle, app_dest)
    if ipa is not None:
        dest = pkg_dir / "OraeAevara.ipa"
        _stage_file(ipa, dest)
        nested["ipa"] = NestedArtifactPin(
            name="ipa",
            path=_repo_rel(dest, root=base),
            sha256=sha256_file(dest),
        )

    # Inventory once so nested app pin can cite the package manifest digest.
    manifest_path, manifest_sha = _write_package_bundle_manifest(pkg_dir, root=base)
    if app_dest is not None:
        nested["app"] = NestedArtifactPin(
            name="app",
            path=_repo_rel(app_dest, root=base).rstrip("/") + "/",
            manifest_sha256=manifest_sha,
        )

    return _finalize_mobile_package(
        root=base,
        pkg_dir=pkg_dir,
        platform="ios",
        role=ROLE_IOS_APPLICATION_PACKAGE,
        architecture=architecture,
        builder=IOS_BUILDER,
        nested=nested,
        preexisting_manifest=(manifest_path, manifest_sha),
    )


def _write_package_bundle_manifest(pkg_dir: Path, *, root: Path) -> tuple[Path, str]:
    """Write bundle_manifest.json inside the application_package directory."""
    if not pkg_dir.is_dir():
        raise MobilePlatformArtifactError(f"Package directory missing: {pkg_dir}")
    import hashlib

    files: list[dict[str, str]] = []
    for path in sorted(pkg_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.name in {"bundle_manifest.json", "platform_artifact_provenance.json"}:
            continue
        rel = path.relative_to(pkg_dir).as_posix()
        files.append({"path": rel, "sha256": sha256_file(path)})

    tree = hashlib.sha256()
    for item in files:
        tree.update(item["path"].encode("utf-8"))
        tree.update(b"\0")
        tree.update(bytes.fromhex(item["sha256"]))
        tree.update(b"\0")

    payload = {
        "schema": BUNDLE_MANIFEST_SCHEMA,
        "bundle_path": _repo_rel(pkg_dir, root=root).rstrip("/") + "/",
        "files": files,
        "tree_sha256": tree.hexdigest(),
    }
    manifest_path = pkg_dir / "bundle_manifest.json"
    manifest_path.write_text(
        json.dumps(payload, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    return manifest_path, sha256_file(manifest_path)


def _finalize_mobile_package(
    *,
    root: Path,
    pkg_dir: Path,
    platform: str,
    role: str,
    architecture: str,
    builder: Mapping[str, str],
    nested: Mapping[str, NestedArtifactPin],
    preexisting_manifest: tuple[Path, str] | None = None,
) -> MobileApplicationPackageRecord:
    if preexisting_manifest is not None:
        manifest_path, manifest_sha = preexisting_manifest
    else:
        manifest_path, manifest_sha = _write_package_bundle_manifest(pkg_dir, root=root)

    prov = pkg_dir / "platform_artifact_provenance.json"
    write_platform_provenance(
        dest=prov,
        role=role,
        platform_name=platform,
        kind=KIND_APPLICATION_PACKAGE,
        artifact_path=pkg_dir,
        sha256=None,
        manifest_sha256=manifest_sha,
        root=root,
    )
    try:
        raw = json.loads(prov.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            raw["schema"] = PLATFORM_ARTIFACT_PROVENANCE_SCHEMA
            raw["builder"] = dict(builder)
            prov.write_text(
                json.dumps(raw, indent=2, sort_keys=False) + "\n", encoding="utf-8"
            )
    except (OSError, json.JSONDecodeError):
        pass

    # Provenance is excluded from inventory; refresh after writing it.
    manifest_path, manifest_sha = _write_package_bundle_manifest(pkg_dir, root=root)

    # Keep nested app pin aligned with final package manifest digest.
    final_nested: dict[str, NestedArtifactPin] = {}
    for name, pin in nested.items():
        if name == "app":
            final_nested[name] = NestedArtifactPin(
                name=pin.name,
                path=pin.path,
                manifest_sha256=manifest_sha,
            )
        else:
            final_nested[name] = pin

    record = MobileApplicationPackageRecord(
        role=role,
        path=_repo_rel(pkg_dir, root=root).rstrip("/") + "/",
        platform=platform,
        architecture=architecture,
        kind=KIND_APPLICATION_PACKAGE,
        builder=dict(builder),
        provenance_ref=_repo_rel(prov, root=root),
        manifest_path=_repo_rel(manifest_path, root=root),
        manifest_sha256=manifest_sha,
        artifacts=final_nested,
        runtime_bundle_sha256=runtime_bundle_digest(root=root),
        optional=True,
    )
    validate_fn = (
        validate_android_metadata if platform == "android" else validate_ios_metadata
    )
    validate_fn(record.to_snapshot_entry())
    verify_nested_artifact_digests(record.to_snapshot_entry(), root=root)
    return record


def _stage_file(src: Path, dest: Path) -> None:
    if not src.is_file():
        raise MobilePlatformArtifactError(f"Source file missing: {src}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.resolve() == dest.resolve():
        return
    if dest.exists():
        dest.unlink()
    dest.write_bytes(src.read_bytes())


def _stage_tree_or_fail(src: Path, dest: Path) -> None:
    import shutil

    if not src.exists():
        raise MobilePlatformArtifactError(f"Source path missing: {src}")
    if src.resolve() == dest.resolve():
        if not src.is_dir():
            raise MobilePlatformArtifactError(
                f"Expected directory for .app bundle: {src}"
            )
        return
    if dest.exists():
        shutil.rmtree(dest) if dest.is_dir() else dest.unlink()
    if src.is_dir():
        shutil.copytree(src, dest)
    else:
        raise MobilePlatformArtifactError(f"Expected directory for .app bundle: {src}")


def host_may_emit_android() -> bool:
    """Advisory only — Phase C does not require SDK presence."""
    return True


def host_may_emit_ios() -> bool:
    """Advisory: iOS packaging typically requires macOS + Xcode (future)."""
    return sys.platform == "darwin"


def collect_mobile_platform_entries(
    *, root: Path
) -> dict[str, dict[str, Any]]:
    """
    Snapshotter helper: pin mobile packages when bundle_manifest.json exists.

    Never invents artifacts. Never builds packages.
    """
    nested: dict[str, dict[str, Any]] = {}
    android_dir = android_application_package_dir(root=root)
    android_manifest = android_dir / "bundle_manifest.json"
    if android_manifest.is_file():
        entry = _entry_from_package_dir(
            root=root,
            pkg_dir=android_dir,
            platform="android",
            role=ROLE_ANDROID_APPLICATION_PACKAGE,
            builder=ANDROID_BUILDER,
            architecture="multi",
            file_keys=("apk", "aab"),
            file_names={"apk": "OraeAevara.apk", "aab": "OraeAevara.aab"},
        )
        if entry is not None:
            nested.setdefault("android", {})["application_package"] = entry

    ios_dir = ios_application_package_dir(root=root)
    ios_manifest = ios_dir / "bundle_manifest.json"
    if ios_manifest.is_file():
        entry = _entry_from_package_dir(
            root=root,
            pkg_dir=ios_dir,
            platform="ios",
            role=ROLE_IOS_APPLICATION_PACKAGE,
            builder=IOS_BUILDER,
            architecture="arm64",
            file_keys=("ipa",),
            file_names={"ipa": "OraeAevara.ipa"},
            app_dir_name="OraeAevara.app",
        )
        if entry is not None:
            nested.setdefault("ios", {})["application_package"] = entry

    return nested


def _entry_from_package_dir(
    *,
    root: Path,
    pkg_dir: Path,
    platform: str,
    role: str,
    builder: Mapping[str, str],
    architecture: str,
    file_keys: tuple[str, ...],
    file_names: Mapping[str, str],
    app_dir_name: str | None = None,
) -> dict[str, Any] | None:
    manifest = pkg_dir / "bundle_manifest.json"
    if not manifest.is_file():
        return None
    artifacts: dict[str, Any] = {}
    for key in file_keys:
        path = pkg_dir / file_names[key]
        if path.is_file():
            artifacts[key] = {
                "path": _repo_rel(path, root=root),
                "sha256": sha256_file(path),
            }
    if app_dir_name:
        app_path = pkg_dir / app_dir_name
        if app_path.is_dir():
            # Prefer nested app inventory if a sibling app-only manifest exists;
            # otherwise pin directory path with package manifest digest.
            artifacts["app"] = {
                "path": _repo_rel(app_path, root=root).rstrip("/") + "/",
                "manifest_sha256": sha256_file(manifest),
            }
    if not artifacts:
        return None

    prov = pkg_dir / "platform_artifact_provenance.json"
    entry: dict[str, Any] = {
        "path": _repo_rel(pkg_dir, root=root).rstrip("/") + "/",
        "platform": platform,
        "architecture": architecture,
        "kind": KIND_APPLICATION_PACKAGE,
        "builder": dict(builder),
        "manifest_path": _repo_rel(manifest, root=root),
        "manifest_sha256": sha256_file(manifest),
        "artifacts": artifacts,
        "optional": True,
        "runtime_bundle_sha256": runtime_bundle_digest(root=root),
    }
    if prov.is_file():
        entry["provenance_ref"] = _repo_rel(prov, root=root)
    else:
        entry["provenance_ref"] = entry["manifest_path"]

    if platform == "android":
        validate_android_metadata(entry)
    else:
        validate_ios_metadata(entry)
    return entry


__all__ = [
    "ANDROID_BUILDER",
    "IOS_BUILDER",
    "KIND_APPLICATION_PACKAGE",
    "MobileApplicationPackageRecord",
    "MobilePlatformArtifactError",
    "ROLE_ANDROID_APPLICATION_PACKAGE",
    "ROLE_IOS_APPLICATION_PACKAGE",
    "android_application_package_dir",
    "collect_mobile_platform_entries",
    "host_may_emit_android",
    "host_may_emit_ios",
    "ios_application_package_dir",
    "register_android_application_package",
    "register_ios_application_package",
    "validate_android_metadata",
    "validate_ios_metadata",
    "verify_nested_artifact_digests",
]
