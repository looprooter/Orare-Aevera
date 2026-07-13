"""Linux AppImage packaging from a Release Snapshot (REL-2C.2).

Consumes certified snapshots via releng.common.
Never rebuilds science or invokes BUILD_GRAPH.

Platform Capability Gate
------------------------
Distinguishes:

  Snapshot invalid → Packaging Gate / Snapshot Reader FAIL

  Snapshot valid but no Linux-runnable desktop_shell
        → Platform Capability Gate FAIL
        → "cannot currently produce a Linux GUI package"

Never wraps Windows PE (.exe) as a Linux AppImage payload.
"""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path
from typing import Callable, Sequence

from buildlib.constants import ROOT
from releng.common.lifecycle import PackagingResult, run_packaging
from releng.common.paths import packages_dir, resolve_repo_path
from releng.common.snapshot import ArtifactRef, SnapshotView
from releng.common.validation import PackagingGateError
from releng.windows.portable import stage_portable_tree, tree_fingerprint

BUILDER_IDENTITY: dict[str, str] = {
    "name": "build_linux_release.py",
    "module": "releng.linux.appimage",
    "package_format": "appimage",
    "appimage_backend": "appimagetool",
}

PLATFORM = "linux"
_WINDOWS_SUFFIXES = frozenset({".exe", ".dll", ".msi", ".bat", ".cmd", ".ps1", ".com"})


class LinuxAppImageError(PackagingGateError):
    """Linux AppImage packaging failure (includes tooling errors)."""


class PlatformCapabilityError(LinuxAppImageError):
    """
    Valid snapshot cannot produce a Linux GUI package.

    Not snapshot corruption. Not BUILD_GRAPH failure.
    """


AppImageBuildFn = Callable[[Path, Path], None]


def package_filename(product_version: str) -> str:
    version = str(product_version).strip()
    if not version:
        raise LinuxAppImageError("product version missing from snapshot")
    return f"OraeAevara-{version}-x86_64.AppImage"


def is_linux_runnable_binary(path: Path) -> bool:
    """Return True if path looks like a Linux-runnable desktop shell."""
    if not path.is_file():
        return False
    suffix = path.suffix.lower()
    if suffix in _WINDOWS_SUFFIXES:
        return False
    with path.open("rb") as handle:
        magic = handle.read(4)
    if magic[:2] == b"MZ":
        return False
    if magic[:4] == b"\x7fELF":
        return True
    if magic[:2] == b"#!":
        return True
    return False


def require_linux_desktop_shell(snapshot: SnapshotView) -> ArtifactRef:
    """
    Platform Capability Gate.

    Snapshot may be fully valid while lacking a Linux GUI shell.
    """
    ref = snapshot.artifacts.get("desktop_shell")
    if ref is None:
        raise PlatformCapabilityError(
            "Platform Capability Gate: this certified snapshot cannot currently "
            "produce a Linux GUI package.\n"
            "Missing core_artifacts.desktop_shell (Linux-runnable).\n"
            "This is not snapshot corruption and not a BUILD_GRAPH failure.\n"
            "When BUILD_GRAPH emits a Linux desktop shell, re-run packaging "
            "against a new snapshot."
        )

    path = resolve_repo_path(ref.path)
    if not path.is_file():
        raise PlatformCapabilityError(
            "Platform Capability Gate: desktop_shell path missing on disk:\n"
            f"{path}\n"
            "Snapshot may still be valid historically; this host cannot stage it."
        )

    if not is_linux_runnable_binary(path):
        raise PlatformCapabilityError(
            "Platform Capability Gate: this certified snapshot cannot currently "
            "produce a Linux GUI package.\n"
            f"desktop_shell is not a Linux-runnable binary: {path}\n"
            "Refusing to wrap Windows PE / non-ELF shells as an AppImage.\n"
            "This is not snapshot corruption and not a BUILD_GRAPH failure."
        )

    return ref


def find_appimagetool(*, extra: Sequence[Path] | None = None) -> Path:
    """Locate appimagetool. Fail closed if missing."""
    candidates: list[Path] = []
    env = os.environ.get("ORAE_APPIMAGETOOL") or os.environ.get("APPIMAGETOOL")
    if env:
        candidates.append(Path(env))
    which = shutil.which("appimagetool")
    if which:
        candidates.append(Path(which))
    home = Path.home()
    candidates.extend(
        [
            home / "bin" / "appimagetool",
            Path("/usr/local/bin/appimagetool"),
            Path("/usr/bin/appimagetool"),
        ]
    )
    if extra:
        candidates.extend(extra)

    seen: set[str] = set()
    for path in candidates:
        key = str(path)
        if not path or key in seen:
            continue
        seen.add(key)
        if path.is_file():
            return path.resolve()

    raise LinuxAppImageError(
        "appimagetool not found.\n"
        "Install appimagetool or set ORAE_APPIMAGETOOL to its path.\n"
        "REL-2C.2 AppImage backend requires appimagetool."
    )


def build_linux_appimage(
    snapshot_id: str,
    *,
    snapshot_manifest_path: Path | None = None,
    require_certified: bool = True,
    output_dir: Path | None = None,
    force: bool = False,
    appimagetool_path: Path | None = None,
    build_fn: AppImageBuildFn | None = None,
) -> PackagingResult:
    """Consume a Release Snapshot and emit a Linux AppImage + package manifest."""

    def _package(snapshot: SnapshotView) -> Path:
        return create_appimage(
            snapshot,
            output_dir=output_dir,
            force=force,
            appimagetool_path=appimagetool_path,
            build_fn=build_fn,
        )

    return run_packaging(
        snapshot_id,
        PLATFORM,
        _package,
        BUILDER_IDENTITY,
        require_certified=require_certified,
        snapshot_manifest_path=snapshot_manifest_path,
    )


def create_appimage(
    snapshot: SnapshotView,
    *,
    output_dir: Path | None = None,
    force: bool = False,
    appimagetool_path: Path | None = None,
    build_fn: AppImageBuildFn | None = None,
) -> Path:
    """Stage snapshot artifacts into an AppDir and build an AppImage."""
    require_linux_desktop_shell(snapshot)

    out_dir = output_dir if output_dir is not None else packages_dir(PLATFORM)
    out_dir.mkdir(parents=True, exist_ok=True)

    image_name = package_filename(snapshot.product_version)
    image_path = out_dir / image_name
    if image_path.exists():
        if not force:
            raise LinuxAppImageError(
                f"Package output already exists (refuse overwrite): {image_path}\n"
                "Pass force=True / --force to replace explicitly."
            )
        image_path.unlink()

    builder = build_fn
    if builder is None:
        tool = appimagetool_path if appimagetool_path is not None else find_appimagetool()

        def _build(appdir: Path, output: Path) -> None:
            _run_appimagetool(tool, appdir, output)

        builder = _build

    with tempfile.TemporaryDirectory(prefix="orae-linux-appimage-") as tmp:
        work = Path(tmp)
        # Reuse Windows portable staging layout (platform-neutral asset wrap).
        # Capability gate already ensured desktop_shell is Linux-runnable.
        app_root = stage_portable_tree(snapshot, work)
        appdir = work / "OraeAevara.AppDir"
        _assemble_appdir(snapshot, app_root, appdir)
        builder(appdir, image_path)

    if not image_path.is_file():
        raise LinuxAppImageError(
            f"AppImage tool did not produce expected output: {image_path}"
        )
    return image_path


def _assemble_appdir(snapshot: SnapshotView, app_root: Path, appdir: Path) -> None:
    appdir.mkdir(parents=True, exist_ok=True)
    staged = appdir / "OraeAevara"
    if staged.exists():
        raise LinuxAppImageError(f"AppDir staging collision: {staged}")
    shutil.copytree(app_root, staged)

    binary = _resolve_staged_binary(staged)
    binary.chmod(binary.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    apprun = appdir / "AppRun"
    apprun.write_text(
        (
            "#!/bin/sh\n"
            "SELF=$(readlink -f \"$0\" 2>/dev/null || echo \"$0\")\n"
            "HERE=$(dirname \"$SELF\")\n"
            f'exec "$HERE/OraeAevara/{binary.name}" "$@"\n'
        ),
        encoding="utf-8",
        newline="\n",
    )
    apprun.chmod(apprun.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    desktop = appdir / "OraeAevara.desktop"
    desktop.write_text(
        (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Orae Aevara\n"
            f"Comment=Orae Aevara {snapshot.product_version} (snapshot-bound AppImage)\n"
            "Exec=OraeAevara\n"
            "Icon=OraeAevara\n"
            "Categories=Education;Science;\n"
            "Terminal=false\n"
        ),
        encoding="utf-8",
        newline="\n",
    )

    # Optional icon seed reserved for future Linux png/svg assets.
    _ = ROOT / "packaging" / "linux"  # presentation assets only; not science

    meta = appdir / "SNAPSHOT.txt"
    meta.write_text(
        (
            "Orae Aevara — Linux AppImage package\n"
            "====================================\n\n"
            f"Product: {snapshot.product_name} {snapshot.product_version}\n"
            f"Snapshot ID: {snapshot.snapshot_id}\n"
            f"Architecture: Runtime {snapshot.architecture_runtime}, "
            f"Calendar {snapshot.architecture_calendar}, "
            f"Cosmology {snapshot.architecture_cosmology}\n\n"
            "This package wraps certified artifacts from a Release Snapshot.\n"
            "It does not rebuild science.\n"
            "This build is unsigned (REL-2C.2). Not an official signed release.\n"
        ),
        encoding="utf-8",
        newline="\n",
    )


def _resolve_staged_binary(staged_root: Path) -> Path:
    preferred = staged_root / "OraeAevara"
    if preferred.is_file() and is_linux_runnable_binary(preferred):
        return preferred
    candidates = [
        p
        for p in staged_root.iterdir()
        if p.is_file() and is_linux_runnable_binary(p)
    ]
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        raise LinuxAppImageError(
            f"No Linux-runnable binary found under staged tree: {staged_root}"
        )
    raise LinuxAppImageError(
        f"Ambiguous Linux binaries under staged tree: {[c.name for c in candidates]}"
    )


def _run_appimagetool(tool: Path, appdir: Path, output: Path) -> None:
    env = os.environ.copy()
    env.setdefault("ARCH", "x86_64")
    try:
        completed = subprocess.run(
            [str(tool), str(appdir), str(output)],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )
    except OSError as exc:
        raise LinuxAppImageError(f"Failed to execute appimagetool: {exc}") from exc

    if completed.returncode != 0:
        raise LinuxAppImageError(
            "appimagetool failed.\n"
            f"tool: {tool}\n"
            f"appdir: {appdir}\n"
            f"output: {output}\n"
            f"exit: {completed.returncode}\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}"
        )


__all__ = [
    "BUILDER_IDENTITY",
    "LinuxAppImageError",
    "PlatformCapabilityError",
    "build_linux_appimage",
    "create_appimage",
    "find_appimagetool",
    "is_linux_runnable_binary",
    "package_filename",
    "require_linux_desktop_shell",
    "tree_fingerprint",
]
