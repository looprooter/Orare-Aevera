"""BUILD_GRAPH Platform Artifact Layer (Phase B).

Certified launch adapters around one Runtime Bundle.
Never rebuilds Calendar / COSMOLOGY / Runtime Bundle / science.

Architecture:
  Platform Adapter → Certified Runtime Bundle → Orae Application

Bootstrap contract (unchanged across platforms):
  Tauri/WebView shell embeds dist/artifacts/frontend
  TypeScript resolves /assets/runtime_bundle (URL transport)
  Only the native host binary / .app wrapper differs per OS.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from buildlib.constants import ROOT
from buildlib.hash_utils import sha256_file, sha256_tree
from buildlib.release_lock import RELEASE_LOCK_FILENAME

PLATFORM_ARTIFACT_PROVENANCE_SCHEMA = "orae.platform_artifact_provenance/v1"
BUNDLE_MANIFEST_SCHEMA = "orae.platform_bundle_manifest/v1"
PLATFORM_ARTIFACT_INDEX_SCHEMA = "orae.platform_artifact_index/v1"

KIND_DESKTOP_SHELL = "desktop_shell"
KIND_APPLICATION_BUNDLE = "application_bundle"

ROLE_WINDOWS_DESKTOP_SHELL = "windows.desktop_shell"
ROLE_LINUX_DESKTOP_SHELL = "linux.desktop_shell"
ROLE_MACOS_APPLICATION_BUNDLE = "macos.application_bundle"

BUILDER_IDENTITY = {
    "name": "emit_platform_artifacts",
    "module": "buildlib.platform_artifacts",
    "graph": "BUILD_GRAPH",
}


class PlatformArtifactError(RuntimeError):
    """Fail-closed platform artifact emission error."""


@dataclass(frozen=True)
class PlatformArtifactRecord:
    """Certified platform artifact metadata (BUILD_GRAPH emission)."""

    role: str
    path: str
    platform: str
    architecture: str
    kind: str
    builder: Mapping[str, str]
    provenance_ref: str
    sha256: str | None = None
    manifest_path: str | None = None
    manifest_sha256: str | None = None
    runtime_bundle_sha256: str | None = None
    optional: bool = True

    def to_snapshot_entry(self) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "path": self.path,
            "platform": self.platform,
            "architecture": self.architecture,
            "kind": self.kind,
            "builder": dict(self.builder),
            "provenance_ref": self.provenance_ref,
            "optional": self.optional,
        }
        if self.sha256 is not None:
            entry["sha256"] = self.sha256
        if self.manifest_path is not None:
            entry["manifest_path"] = self.manifest_path
        if self.manifest_sha256 is not None:
            entry["manifest_sha256"] = self.manifest_sha256
        if self.runtime_bundle_sha256 is not None:
            entry["runtime_bundle_sha256"] = self.runtime_bundle_sha256
        return entry


@dataclass(frozen=True)
class PlatformArtifactEmissionResult:
    records: Mapping[str, PlatformArtifactRecord]
    index_path: Path
    mobile_entries: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    matrix_path: Path | None = None

    @property
    def windows(self) -> PlatformArtifactRecord | None:
        return self.records.get(ROLE_WINDOWS_DESKTOP_SHELL)

    @property
    def linux(self) -> PlatformArtifactRecord | None:
        return self.records.get(ROLE_LINUX_DESKTOP_SHELL)

    @property
    def macos(self) -> PlatformArtifactRecord | None:
        return self.records.get(ROLE_MACOS_APPLICATION_BUNDLE)

    @property
    def all_roles(self) -> list[str]:
        return sorted(set(self.records) | set(self.mobile_entries))


def platform_artifact_index_path(*, root: Path | None = None) -> Path:
    base = root if root is not None else ROOT
    return base / "dist" / "artifacts" / "platforms" / "platform_artifact_index.json"


def legacy_windows_desktop_shell(*, root: Path | None = None) -> Path:
    base = root if root is not None else ROOT
    return base / "dist" / "artifacts" / "desktop" / "tauri" / "OraeAevara.exe"


def windows_desktop_shell_path(*, root: Path | None = None) -> Path:
    base = root if root is not None else ROOT
    return (
        base
        / "dist"
        / "artifacts"
        / "platforms"
        / "windows"
        / "desktop_shell"
        / "OraeAevara.exe"
    )


def linux_desktop_shell_path(*, root: Path | None = None) -> Path:
    base = root if root is not None else ROOT
    return (
        base
        / "dist"
        / "artifacts"
        / "platforms"
        / "linux"
        / "desktop_shell"
        / "OraeAevara"
    )


def macos_app_bundle_path(*, root: Path | None = None) -> Path:
    base = root if root is not None else ROOT
    return (
        base
        / "dist"
        / "artifacts"
        / "platforms"
        / "macos"
        / "application_bundle"
        / "OraeAevara.app"
    )


def host_architecture() -> str:
    machine = platform.machine().lower()
    if machine in {"x86_64", "amd64"}:
        return "x86_64"
    if machine in {"arm64", "aarch64"}:
        return "arm64"
    return machine or "unknown"


def runtime_bundle_digest(*, root: Path | None = None) -> str | None:
    base = root if root is not None else ROOT
    manifest = base / "dist" / "runtime_bundle" / "manifest.json"
    if not manifest.is_file():
        return None
    return sha256_file(manifest)


def _repo_rel(path: Path, *, root: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(root.resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


def _copy_file_preserving(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()
    shutil.copy2(src, dest)


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(dict(payload), indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )


def write_platform_provenance(
    *,
    dest: Path,
    role: str,
    platform_name: str,
    kind: str,
    artifact_path: Path,
    sha256: str | None,
    manifest_sha256: str | None,
    root: Path,
) -> Path:
    payload = {
        "schema": PLATFORM_ARTIFACT_PROVENANCE_SCHEMA,
        "role": role,
        "platform": platform_name,
        "kind": kind,
        "artifact_path": _repo_rel(artifact_path, root=root),
        "sha256": sha256,
        "manifest_sha256": manifest_sha256,
        "runtime_bundle_sha256": runtime_bundle_digest(root=root),
        "builder": dict(BUILDER_IDENTITY),
        "bootstrap_contract": {
            "runtime_discovery": "url:/assets/runtime_bundle",
            "frontend_embed": "dist/artifacts/frontend (Tauri frontendDist)",
            "science_authority": "Runtime Bundle — not duplicated in launcher",
        },
    }
    _write_json(dest, payload)
    return dest


def write_bundle_manifest(bundle_root: Path, *, root: Path) -> tuple[Path, str]:
    """Deterministic file inventory + digest for directory bundles (.app)."""
    if not bundle_root.is_dir():
        raise PlatformArtifactError(f"Bundle root missing: {bundle_root}")

    files: list[dict[str, str]] = []
    for path in sorted(bundle_root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(bundle_root).as_posix()
        files.append({"path": rel, "sha256": sha256_file(path)})

    payload = {
        "schema": BUNDLE_MANIFEST_SCHEMA,
        "bundle_path": _repo_rel(bundle_root, root=root),
        "files": files,
        "tree_sha256": sha256_tree(bundle_root),
    }
    manifest_path = bundle_root.parent / "bundle_manifest.json"
    _write_json(manifest_path, payload)
    return manifest_path, sha256_file(manifest_path)


def emit_windows_desktop_shell(
    *,
    root: Path | None = None,
    source: Path | None = None,
) -> PlatformArtifactRecord | None:
    """
    Migrate / alias Windows PE into platforms/windows/desktop_shell/.

    Lowest-risk Option A: copy from legacy desktop/tauri/ path; keep legacy file.
    Byte-identical copy preserves hashes and runtime behavior.
    """
    base = (root if root is not None else ROOT).resolve()
    src = source
    if src is None:
        legacy = legacy_windows_desktop_shell(root=base)
        platform_path = windows_desktop_shell_path(root=base)
        if legacy.is_file():
            src = legacy
        elif platform_path.is_file():
            src = platform_path
        else:
            # Non-Windows hosts may stage as OraeAevara without .exe
            bare = base / "dist" / "artifacts" / "desktop" / "tauri" / "OraeAevara"
            if bare.is_file() and sys.platform == "win32":
                # Unexpected bare name on Windows — ignore
                return None
            if bare.is_file():
                return None
            return None

    if not src.is_file():
        return None

    dest = windows_desktop_shell_path(root=base)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _copy_file_preserving(src, dest)

    # Compatibility bridge: keep legacy path populated with identical bytes.
    legacy = legacy_windows_desktop_shell(root=base)
    if src.resolve() != legacy.resolve():
        if not legacy.is_file() or sha256_file(legacy) != sha256_file(dest):
            _copy_file_preserving(dest, legacy)
    elif sha256_file(legacy) != sha256_file(dest):
        raise PlatformArtifactError(
            "Windows desktop_shell migration hash mismatch between legacy and "
            f"platform paths:\n  legacy={legacy}\n  platform={dest}"
        )

    digest = sha256_file(dest)
    if legacy.is_file() and sha256_file(legacy) != digest:
        raise PlatformArtifactError(
            "Compatibility bridge failed: legacy OraeAevara.exe digest differs "
            "from platforms/windows/desktop_shell/OraeAevara.exe"
        )

    prov = dest.parent / "platform_artifact_provenance.json"
    write_platform_provenance(
        dest=prov,
        role=ROLE_WINDOWS_DESKTOP_SHELL,
        platform_name="windows",
        kind=KIND_DESKTOP_SHELL,
        artifact_path=dest,
        sha256=digest,
        manifest_sha256=None,
        root=base,
    )

    return PlatformArtifactRecord(
        role=ROLE_WINDOWS_DESKTOP_SHELL,
        path=_repo_rel(dest, root=base),
        platform="windows",
        architecture=host_architecture() if sys.platform == "win32" else "x86_64",
        kind=KIND_DESKTOP_SHELL,
        builder=dict(BUILDER_IDENTITY),
        provenance_ref=_repo_rel(prov, root=base),
        sha256=digest,
        runtime_bundle_sha256=runtime_bundle_digest(root=base),
        optional=True,
    )


def _is_elf(path: Path) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as handle:
        return handle.read(4) == b"\x7fELF"


def _is_mach_o_or_script(path: Path) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as handle:
        magic = handle.read(4)
    # Mach-O fat/thin magics or shebang (dev stubs)
    if magic[:2] == b"#!":
        return True
    return magic in {b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"}


def resolve_linux_shell_source(*, root: Path) -> Path | None:
    """Locate a Linux-runnable Tauri/shell binary for emission (host-gated)."""
    env = os.environ.get("ORAE_LINUX_DESKTOP_SHELL", "").strip()
    if env:
        candidate = Path(env)
        if candidate.is_file():
            return candidate

    # Native Linux cargo/staged outputs
    candidates = [
        root / "dist" / "artifacts" / "desktop" / "tauri" / "OraeAevara",
        root / "tauri" / "src-tauri" / "target" / "release" / "orae-aevara",
        root / "tauri" / "src-tauri" / "target" / "release" / "OraeAevara",
        root / "tauri" / "src-tauri" / "target" / "x86_64-unknown-linux-gnu" / "release" / "orae-aevara",
    ]
    for path in candidates:
        if _is_elf(path):
            return path

    if sys.platform.startswith("linux"):
        # Host is Linux but no ELF found yet
        for path in candidates:
            if path.is_file():
                return path
    return None


def emit_linux_desktop_shell(
    *,
    root: Path | None = None,
    source: Path | None = None,
    require: bool = False,
) -> PlatformArtifactRecord | None:
    """
    Emit platforms/linux/desktop_shell/OraeAevara (ELF adapter).

    Same Tauri/WebView + /assets/runtime_bundle bootstrap as Windows.
    Does not duplicate Runtime Bundle or science.
    """
    base = (root if root is not None else ROOT).resolve()
    src = source if source is not None else resolve_linux_shell_source(root=base)
    if src is None:
        if require:
            raise PlatformArtifactError(
                "Linux desktop_shell required but no ELF source found.\n"
                "Build Tauri on Linux, or set ORAE_LINUX_DESKTOP_SHELL."
            )
        return None

    if not _is_elf(src) and not (
        src.is_file() and src.read_bytes()[:2] == b"#!"
    ):
        if require:
            raise PlatformArtifactError(
                f"Linux desktop_shell source is not ELF/shebang: {src}"
            )
        return None

    dest = linux_desktop_shell_path(root=base)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _copy_file_preserving(src, dest)
    dest.chmod(dest.stat().st_mode | 0o111)

    digest = sha256_file(dest)
    prov = dest.parent / "platform_artifact_provenance.json"
    write_platform_provenance(
        dest=prov,
        role=ROLE_LINUX_DESKTOP_SHELL,
        platform_name="linux",
        kind=KIND_DESKTOP_SHELL,
        artifact_path=dest,
        sha256=digest,
        manifest_sha256=None,
        root=base,
    )

    return PlatformArtifactRecord(
        role=ROLE_LINUX_DESKTOP_SHELL,
        path=_repo_rel(dest, root=base),
        platform="linux",
        architecture=host_architecture() if sys.platform.startswith("linux") else "x86_64",
        kind=KIND_DESKTOP_SHELL,
        builder=dict(BUILDER_IDENTITY),
        provenance_ref=_repo_rel(prov, root=base),
        sha256=digest,
        runtime_bundle_sha256=runtime_bundle_digest(root=base),
        optional=True,
    )


def resolve_macos_binary_source(*, root: Path) -> Path | None:
    env = os.environ.get("ORAE_MACOS_DESKTOP_SHELL", "").strip()
    if env:
        candidate = Path(env)
        if candidate.is_file() or (candidate.is_dir() and candidate.suffix == ".app"):
            return candidate

    candidates = [
        root
        / "tauri"
        / "src-tauri"
        / "target"
        / "release"
        / "bundle"
        / "macos"
        / "Orae Aevara.app",
        root
        / "tauri"
        / "src-tauri"
        / "target"
        / "release"
        / "bundle"
        / "macos"
        / "OraeAevara.app",
        root / "tauri" / "src-tauri" / "target" / "release" / "orae-aevara",
        root / "tauri" / "src-tauri" / "target" / "release" / "OraeAevara",
    ]
    for path in candidates:
        if path.exists():
            return path
    return None


def _assemble_macos_app_from_binary(binary: Path, app_root: Path, *, root: Path) -> None:
    """Minimal native .app layout wrapping a Mach-O / executable adapter."""
    if app_root.exists():
        shutil.rmtree(app_root)
    macos_dir = app_root / "Contents" / "MacOS"
    macos_dir.mkdir(parents=True)
    dest_bin = macos_dir / "OraeAevara"
    _copy_file_preserving(binary, dest_bin)
    dest_bin.chmod(dest_bin.stat().st_mode | 0o111)

    plist = app_root / "Contents" / "Info.plist"
    plist.write_text(
        (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
            '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            '<plist version="1.0">\n'
            "<dict>\n"
            "  <key>CFBundleName</key><string>Orae Aevara</string>\n"
            "  <key>CFBundleDisplayName</key><string>Orae Aevara</string>\n"
            "  <key>CFBundleIdentifier</key>"
            "<string>com.oraeaevara.desktop</string>\n"
            "  <key>CFBundleVersion</key><string>1.0.1</string>\n"
            "  <key>CFBundleShortVersionString</key><string>1.0.1</string>\n"
            "  <key>CFBundleExecutable</key><string>OraeAevara</string>\n"
            "  <key>CFBundlePackageType</key><string>APPL</string>\n"
            "  <key>LSMinimumSystemVersion</key><string>10.15</string>\n"
            "</dict>\n"
            "</plist>\n"
        ),
        encoding="utf-8",
        newline="\n",
    )

    readme = app_root / "Contents" / "Resources" / "SNAPSHOT_NOTE.txt"
    readme.parent.mkdir(parents=True, exist_ok=True)
    rb = runtime_bundle_digest(root=root) or "unavailable"
    readme.write_text(
        (
            "Orae Aevara — macOS application bundle (BUILD_GRAPH platform adapter)\n"
            "This wrapper hosts the certified Runtime Bundle via the shared\n"
            "frontend embed (/assets/runtime_bundle). It does not rebuild science.\n"
            f"runtime_bundle_manifest_sha256={rb}\n"
        ),
        encoding="utf-8",
        newline="\n",
    )


def emit_macos_application_bundle(
    *,
    root: Path | None = None,
    source: Path | None = None,
    require: bool = False,
) -> PlatformArtifactRecord | None:
    """
    Emit platforms/macos/application_bundle/OraeAevara.app.

    Same Runtime Bundle bootstrap contract; adapter-only.
    """
    base = (root if root is not None else ROOT).resolve()
    src = source if source is not None else resolve_macos_binary_source(root=base)
    if src is None:
        if require:
            raise PlatformArtifactError(
                "macOS application_bundle required but no source found.\n"
                "Build Tauri on macOS, or set ORAE_MACOS_DESKTOP_SHELL."
            )
        return None

    dest = macos_app_bundle_path(root=base)
    dest.parent.mkdir(parents=True, exist_ok=True)

    if src.is_dir() and src.name.endswith(".app"):
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest)
    elif src.is_file():
        _assemble_macos_app_from_binary(src, dest, root=base)
    else:
        if require:
            raise PlatformArtifactError(f"Invalid macOS application source: {src}")
        return None

    manifest_path, manifest_sha = write_bundle_manifest(dest, root=base)
    prov = dest.parent / "platform_artifact_provenance.json"
    write_platform_provenance(
        dest=prov,
        role=ROLE_MACOS_APPLICATION_BUNDLE,
        platform_name="macos",
        kind=KIND_APPLICATION_BUNDLE,
        artifact_path=dest,
        sha256=None,
        manifest_sha256=manifest_sha,
        root=base,
    )

    return PlatformArtifactRecord(
        role=ROLE_MACOS_APPLICATION_BUNDLE,
        path=_repo_rel(dest, root=base).rstrip("/") + "/",
        platform="macos",
        architecture=host_architecture() if sys.platform == "darwin" else "universal",
        kind=KIND_APPLICATION_BUNDLE,
        builder=dict(BUILDER_IDENTITY),
        provenance_ref=_repo_rel(prov, root=base),
        manifest_path=_repo_rel(manifest_path, root=base),
        manifest_sha256=manifest_sha,
        runtime_bundle_sha256=runtime_bundle_digest(root=base),
        optional=True,
    )


def require_runtime_bundle_binding(
    entry: Mapping[str, Any], *, root: Path | None = None
) -> None:
    """Fail closed if artifact claims a Runtime Bundle digest that does not match live RB."""
    expected = runtime_bundle_digest(root=root)
    claimed = entry.get("runtime_bundle_sha256")
    if not expected:
        return
    if claimed is None:
        raise PlatformArtifactError(
            "Platform artifact missing runtime_bundle_sha256 binding"
        )
    if str(claimed).lower() != expected.lower():
        raise PlatformArtifactError(
            "Platform artifact Runtime Bundle binding mismatch.\n"
            f"artifact claims: {claimed}\n"
            f"live Runtime Bundle manifest: {expected}\n"
            "Adapters must bind the certified Runtime Bundle — never a fork."
        )


def emit_desktop_platform_artifacts(
    *,
    root: Path | None = None,
    windows_source: Path | None = None,
    linux_source: Path | None = None,
    macos_source: Path | None = None,
    require_windows: bool = False,
    require_linux: bool = False,
    require_macos: bool = False,
) -> PlatformArtifactEmissionResult:
    """Emit desktop adapters only. Prefer emit_platform_artifacts (Phase E)."""
    return emit_platform_artifacts(
        root=root,
        windows_source=windows_source,
        linux_source=linux_source,
        macos_source=macos_source,
        require_windows=require_windows,
        require_linux=require_linux,
        require_macos=require_macos,
        include_mobile=False,
    )


def emit_platform_artifacts(
    *,
    root: Path | None = None,
    windows_source: Path | None = None,
    linux_source: Path | None = None,
    macos_source: Path | None = None,
    android_apk: Path | None = None,
    android_aab: Path | None = None,
    ios_app: Path | None = None,
    ios_ipa: Path | None = None,
    require_windows: bool = False,
    require_linux: bool = False,
    require_macos: bool = False,
    require_android: bool = False,
    require_ios: bool = False,
    include_mobile: bool = True,
    write_matrix: bool = True,
) -> PlatformArtifactEmissionResult:
    """
    Emit all host-available platform artifacts (desktop + optional mobile).

    Never rebuilds science. Never creates REL packages.
    Missing platforms are omitted (not invented).
    """
    from buildlib.platform_matrix import (
        inspect_host_capabilities,
        write_capability_matrix,
    )
    from buildlib.platform_mobile import (
        register_android_application_package,
        register_ios_application_package,
    )

    base = (root if root is not None else ROOT).resolve()
    (base / "dist" / "artifacts" / "platforms").mkdir(parents=True, exist_ok=True)

    # Science authority fingerprint before adapter emission
    before_rb = runtime_bundle_digest(root=base)

    records: dict[str, PlatformArtifactRecord] = {}
    mobile_entries: dict[str, dict[str, Any]] = {}

    win = emit_windows_desktop_shell(root=base, source=windows_source)
    if win is not None:
        require_runtime_bundle_binding(win.to_snapshot_entry(), root=base)
        records[win.role] = win
    elif require_windows:
        raise PlatformArtifactError(
            "Windows desktop_shell required but OraeAevara.exe not found under "
            "dist/artifacts/desktop/tauri/ or platforms/windows/desktop_shell/"
        )

    linux = emit_linux_desktop_shell(
        root=base, source=linux_source, require=require_linux
    )
    if linux is not None:
        require_runtime_bundle_binding(linux.to_snapshot_entry(), root=base)
        records[linux.role] = linux

    macos = emit_macos_application_bundle(
        root=base, source=macos_source, require=require_macos
    )
    if macos is not None:
        require_runtime_bundle_binding(macos.to_snapshot_entry(), root=base)
        records[macos.role] = macos

    if include_mobile:
        apk = android_apk
        aab = android_aab
        if apk is None:
            env_apk = os.environ.get("ORAE_ANDROID_APK", "").strip()
            apk = Path(env_apk) if env_apk else None
        if aab is None:
            env_aab = os.environ.get("ORAE_ANDROID_AAB", "").strip()
            aab = Path(env_aab) if env_aab else None
        if apk is not None or aab is not None:
            android = register_android_application_package(
                root=base, apk=apk, aab=aab
            )
            entry = android.to_snapshot_entry()
            require_runtime_bundle_binding(entry, root=base)
            mobile_entries[android.role] = entry
        elif require_android:
            raise PlatformArtifactError(
                "Android application_package required but no APK/AAB source.\n"
                "Pass android_apk/android_aab or set ORAE_ANDROID_APK/AAB."
            )

        app = ios_app
        ipa = ios_ipa
        if app is None:
            env_app = os.environ.get("ORAE_IOS_APP", "").strip()
            app = Path(env_app) if env_app else None
        if ipa is None:
            env_ipa = os.environ.get("ORAE_IOS_IPA", "").strip()
            ipa = Path(env_ipa) if env_ipa else None
        if app is not None or ipa is not None:
            ios = register_ios_application_package(
                root=base, app_bundle=app, ipa=ipa
            )
            entry = ios.to_snapshot_entry()
            require_runtime_bundle_binding(entry, root=base)
            mobile_entries[ios.role] = entry
        elif require_ios:
            raise PlatformArtifactError(
                "iOS application_package required but no .app/IPA source.\n"
                "Pass ios_app/ios_ipa or set ORAE_IOS_APP/IPA."
            )

    after_rb = runtime_bundle_digest(root=base)
    if before_rb != after_rb:
        raise PlatformArtifactError(
            "Runtime Bundle digest changed during platform artifact emission — "
            "forbidden. Platform adapters must not mutate science."
        )

    nested = _records_to_nested(records)
    for role, entry in mobile_entries.items():
        platform = str(entry.get("platform") or "")
        kind = str(entry.get("kind") or "")
        if platform and kind:
            nested.setdefault(platform, {})[kind] = entry

    matrix = inspect_host_capabilities(root=base)
    matrix_path = None
    if write_matrix:
        matrix_path = write_capability_matrix(matrix, root=base)

    index = {
        "schema": PLATFORM_ARTIFACT_INDEX_SCHEMA,
        "builder": dict(BUILDER_IDENTITY),
        "runtime_bundle_sha256": after_rb,
        "release_lock": _repo_rel(
            base / "dist" / "artifacts" / "desktop" / RELEASE_LOCK_FILENAME,
            root=base,
        )
        if (base / "dist" / "artifacts" / "desktop" / RELEASE_LOCK_FILENAME).is_file()
        else None,
        "host_capability_matrix": matrix.to_dict(),
        "artifacts": {
            **{role: record.to_snapshot_entry() for role, record in records.items()},
            **mobile_entries,
        },
        "platform_artifacts": nested,
    }
    index_path = platform_artifact_index_path(root=base)
    _write_json(index_path, index)

    return PlatformArtifactEmissionResult(
        records=records,
        index_path=index_path,
        mobile_entries=mobile_entries,
        matrix_path=matrix_path,
    )


def _records_to_nested(
    records: Mapping[str, PlatformArtifactRecord],
) -> dict[str, dict[str, Any]]:
    nested: dict[str, dict[str, Any]] = {}
    for record in records.values():
        nested.setdefault(record.platform, {})[record.kind] = record.to_snapshot_entry()
    return nested


def load_platform_artifact_index(
    *, root: Path | None = None
) -> dict[str, Any] | None:
    path = platform_artifact_index_path(root=root)
    if not path.is_file():
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise PlatformArtifactError(f"Invalid platform artifact index: {path}")
    return raw


__all__ = [
    "BUILDER_IDENTITY",
    "KIND_APPLICATION_BUNDLE",
    "KIND_DESKTOP_SHELL",
    "PlatformArtifactEmissionResult",
    "PlatformArtifactError",
    "PlatformArtifactRecord",
    "ROLE_LINUX_DESKTOP_SHELL",
    "ROLE_MACOS_APPLICATION_BUNDLE",
    "ROLE_WINDOWS_DESKTOP_SHELL",
    "emit_desktop_platform_artifacts",
    "emit_linux_desktop_shell",
    "emit_macos_application_bundle",
    "emit_platform_artifacts",
    "emit_windows_desktop_shell",
    "host_architecture",
    "legacy_windows_desktop_shell",
    "linux_desktop_shell_path",
    "load_platform_artifact_index",
    "macos_app_bundle_path",
    "platform_artifact_index_path",
    "require_runtime_bundle_binding",
    "runtime_bundle_digest",
    "windows_desktop_shell_path",
]
