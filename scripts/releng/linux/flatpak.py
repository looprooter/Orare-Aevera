"""Linux Flatpak packaging from a Release Snapshot (REL-2C.4).

Consumes certified snapshots via releng.common.
Never rebuilds science or invokes BUILD_GRAPH.

Uses the same Platform Capability Gate and stage_portable_tree staging
as the AppImage builder. Flatpak tooling is isolated behind helpers so
tests can inject build_fn without installing flatpak-builder.
"""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path
from typing import Callable, Sequence

from releng.common.lifecycle import PackagingResult, run_packaging
from releng.common.paths import packages_dir
from releng.common.snapshot import SnapshotView
from releng.common.validation import PackagingGateError
from releng.linux.capability import (
    PlatformCapabilityError,
    is_linux_runnable_binary,
    require_linux_desktop_shell,
)
from releng.desktop.staging import stage_portable_tree, tree_fingerprint

BUILDER_IDENTITY: dict[str, str] = {
    "name": "build_linux_release.py",
    "module": "releng.linux.flatpak",
    "package_format": "flatpak",
    "flatpak_backend": "flatpak-builder",
}

PLATFORM = "linux"
FLATPAK_APP_ID = "org.oraeaevara.OraeAevara"

# Prepared Flatpak source tree → output .flatpak
FlatpakBuildFn = Callable[[Path, Path], None]


class LinuxFlatpakError(PackagingGateError):
    """Linux Flatpak packaging failure (includes tooling errors)."""


def package_filename(product_version: str) -> str:
    version = str(product_version).strip()
    if not version:
        raise LinuxFlatpakError("product version missing from snapshot")
    return f"OraeAevara-{version}-x86_64.flatpak"


def find_flatpak_builder(*, extra: Sequence[Path] | None = None) -> Path:
    """Locate flatpak-builder. Fail closed if missing."""
    return _find_tool(
        "flatpak-builder",
        env_keys=("ORAE_FLATPAK_BUILDER", "FLATPAK_BUILDER"),
        extra=extra,
        hint="Install flatpak-builder or set ORAE_FLATPAK_BUILDER.",
    )


def find_flatpak(*, extra: Sequence[Path] | None = None) -> Path:
    """Locate flatpak CLI (for build-bundle). Fail closed if missing."""
    return _find_tool(
        "flatpak",
        env_keys=("ORAE_FLATPAK", "FLATPAK"),
        extra=extra,
        hint="Install flatpak or set ORAE_FLATPAK.",
    )


def _find_tool(
    name: str,
    *,
    env_keys: Sequence[str],
    extra: Sequence[Path] | None,
    hint: str,
) -> Path:
    candidates: list[Path] = []
    for key in env_keys:
        env = os.environ.get(key)
        if env and env.strip():
            candidates.append(Path(env))
    which = shutil.which(name)
    if which:
        candidates.append(Path(which))
    home = Path.home()
    candidates.extend(
        [
            home / "bin" / name,
            Path("/usr/local/bin") / name,
            Path("/usr/bin") / name,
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

    raise LinuxFlatpakError(
        f"{name} not found.\n{hint}\nREL-2C.4 Flatpak backend requires {name}."
    )


def build_linux_flatpak(
    snapshot_id: str,
    *,
    snapshot_manifest_path: Path | None = None,
    require_certified: bool = True,
    output_dir: Path | None = None,
    force: bool = False,
    flatpak_builder_path: Path | None = None,
    flatpak_path: Path | None = None,
    build_fn: FlatpakBuildFn | None = None,
) -> PackagingResult:
    """Consume a Release Snapshot and emit a Flatpak bundle + package manifest."""

    def _package(snapshot: SnapshotView) -> Path:
        return create_flatpak(
            snapshot,
            output_dir=output_dir,
            force=force,
            flatpak_builder_path=flatpak_builder_path,
            flatpak_path=flatpak_path,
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


def create_flatpak(
    snapshot: SnapshotView,
    *,
    output_dir: Path | None = None,
    force: bool = False,
    flatpak_builder_path: Path | None = None,
    flatpak_path: Path | None = None,
    build_fn: FlatpakBuildFn | None = None,
) -> Path:
    """
    Stage snapshot artifacts (same tree as AppImage) and build a Flatpak bundle.

    Shared staging: stage_portable_tree after Platform Capability Gate.
    """
    shell = require_linux_desktop_shell(snapshot)

    out_dir = output_dir if output_dir is not None else packages_dir(PLATFORM)
    out_dir.mkdir(parents=True, exist_ok=True)

    bundle_name = package_filename(snapshot.product_version)
    bundle_path = out_dir / bundle_name
    if bundle_path.exists():
        if not force:
            raise LinuxFlatpakError(
                f"Package output already exists (refuse overwrite): {bundle_path}\n"
                "Pass force=True / --force to replace explicitly."
            )
        bundle_path.unlink()

    builder = build_fn
    if builder is None:
        tool = (
            flatpak_builder_path
            if flatpak_builder_path is not None
            else find_flatpak_builder()
        )
        flatpak_cli = flatpak_path if flatpak_path is not None else find_flatpak()

        def _build(build_root: Path, output: Path) -> None:
            _run_flatpak_build(tool, flatpak_cli, build_root, output)

        builder = _build

    with tempfile.TemporaryDirectory(prefix="orae-linux-flatpak-") as tmp:
        work = Path(tmp)
        # Exact same staging tree as AppImage (REL-2C.4 shared staging).
        app_root = stage_portable_tree(snapshot, work, desktop_shell=shell)
        build_root = work / "flatpak-src"
        _assemble_flatpak_sources(snapshot, app_root, build_root)
        builder(build_root, bundle_path)

    if not bundle_path.is_file():
        raise LinuxFlatpakError(
            f"Flatpak tooling did not produce expected output: {bundle_path}"
        )
    return bundle_path


def _assemble_flatpak_sources(
    snapshot: SnapshotView, app_root: Path, build_root: Path
) -> None:
    """
    Prepare a flatpak-builder source tree from the shared portable stage.

    Layout:
      build_root/
        files/          — staged portable tree (same contents as AppImage wrap)
        OraeAevara.desktop
        org.oraeaevara.OraeAevara.yml
        SNAPSHOT.txt
    """
    build_root.mkdir(parents=True, exist_ok=True)
    files_dir = build_root / "files"
    if files_dir.exists():
        raise LinuxFlatpakError(f"Flatpak staging collision: {files_dir}")
    shutil.copytree(app_root, files_dir)

    binary = _resolve_staged_binary(files_dir)
    binary.chmod(binary.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    command = binary.name

    desktop = build_root / "OraeAevara.desktop"
    desktop.write_text(
        (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Orae Aevara\n"
            f"Comment=Orae Aevara {snapshot.product_version} (snapshot-bound Flatpak)\n"
            f"Exec={command}\n"
            "Icon=OraeAevara\n"
            "Categories=Education;Science;\n"
            "Terminal=false\n"
        ),
        encoding="utf-8",
        newline="\n",
    )

    manifest = build_root / f"{FLATPAK_APP_ID}.yml"
    manifest.write_text(
        _flatpak_manifest_yaml(
            app_id=FLATPAK_APP_ID,
            command=command,
            product_version=snapshot.product_version,
        ),
        encoding="utf-8",
        newline="\n",
    )

    meta = build_root / "SNAPSHOT.txt"
    meta.write_text(
        (
            "Orae Aevara — Linux Flatpak package\n"
            "===================================\n\n"
            f"Product: {snapshot.product_name} {snapshot.product_version}\n"
            f"Snapshot ID: {snapshot.snapshot_id}\n"
            f"Flatpak ID: {FLATPAK_APP_ID}\n"
            f"Architecture: Runtime {snapshot.architecture_runtime}, "
            f"Calendar {snapshot.architecture_calendar}, "
            f"Cosmology {snapshot.architecture_cosmology}\n\n"
            "This package wraps certified artifacts from a Release Snapshot.\n"
            "It does not rebuild science.\n"
            "This build is unsigned (REL-2C.4). Not an official signed release.\n"
            "Not published to Flathub (out of scope for REL-2C.4).\n"
        ),
        encoding="utf-8",
        newline="\n",
    )


def _flatpak_manifest_yaml(
    *, app_id: str, command: str, product_version: str
) -> str:
    """
    Minimal flatpak-builder manifest (inline template — packaging presentation).

    Uses a local dir source of the already-staged certified tree. Runtime is
    org.freedesktop.Platform — Flatpak host runtime only; not Orae Runtime Bundle.
    """
    return (
        f"app-id: {app_id}\n"
        "runtime: org.freedesktop.Platform\n"
        "runtime-version: '23.08'\n"
        "sdk: org.freedesktop.Sdk\n"
        f"command: {command}\n"
        "finish-args:\n"
        "  - --share=ipc\n"
        "  - --socket=fallback-x11\n"
        "  - --socket=wayland\n"
        "  - --device=dri\n"
        "  - --filesystem=home\n"
        "modules:\n"
        "  - name: orae-aevara\n"
        "    buildsystem: simple\n"
        "    build-commands:\n"
        "      - install -d /app/bin /app/share/orae-aevara /app/share/applications\n"
        "      - cp -a files/. /app/share/orae-aevara/\n"
        f"      - ln -s /app/share/orae-aevara/{command} /app/bin/{command}\n"
        f"      - install -Dm644 OraeAevara.desktop "
        f"/app/share/applications/{app_id}.desktop\n"
        "    sources:\n"
        "      - type: dir\n"
        "        path: .\n"
        f"# product_version: {product_version}\n"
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
        raise LinuxFlatpakError(
            f"No Linux-runnable binary found under staged tree: {staged_root}"
        )
    raise LinuxFlatpakError(
        f"Ambiguous Linux binaries under staged tree: {[c.name for c in candidates]}"
    )


def _run_flatpak_build(
    flatpak_builder: Path,
    flatpak_cli: Path,
    build_root: Path,
    output: Path,
) -> None:
    """
    flatpak-builder → ostree repo → flatpak build-bundle → .flatpak

    Isolated so tests never need real Flatpak tooling.
    """
    work = build_root.parent / "flatpak-work"
    work.mkdir(parents=True, exist_ok=True)
    build_dir = work / "build"
    repo_dir = work / "repo"
    manifest = build_root / f"{FLATPAK_APP_ID}.yml"
    if not manifest.is_file():
        raise LinuxFlatpakError(f"Flatpak manifest missing: {manifest}")

    try:
        completed = subprocess.run(
            [
                str(flatpak_builder),
                "--force-clean",
                "--repo",
                str(repo_dir),
                str(build_dir),
                str(manifest),
            ],
            check=False,
            capture_output=True,
            text=True,
            cwd=str(build_root),
        )
    except OSError as exc:
        raise LinuxFlatpakError(f"Failed to execute flatpak-builder: {exc}") from exc

    if completed.returncode != 0:
        raise LinuxFlatpakError(
            "flatpak-builder failed.\n"
            f"tool: {flatpak_builder}\n"
            f"manifest: {manifest}\n"
            f"exit: {completed.returncode}\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}"
        )

    try:
        bundled = subprocess.run(
            [
                str(flatpak_cli),
                "build-bundle",
                str(repo_dir),
                str(output),
                FLATPAK_APP_ID,
            ],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        raise LinuxFlatpakError(f"Failed to execute flatpak build-bundle: {exc}") from exc

    if bundled.returncode != 0:
        raise LinuxFlatpakError(
            "flatpak build-bundle failed.\n"
            f"tool: {flatpak_cli}\n"
            f"repo: {repo_dir}\n"
            f"output: {output}\n"
            f"exit: {bundled.returncode}\n"
            f"stdout:\n{bundled.stdout}\n"
            f"stderr:\n{bundled.stderr}"
        )


__all__ = [
    "BUILDER_IDENTITY",
    "FLATPAK_APP_ID",
    "LinuxFlatpakError",
    "PlatformCapabilityError",
    "build_linux_flatpak",
    "create_flatpak",
    "find_flatpak",
    "find_flatpak_builder",
    "is_linux_runnable_binary",
    "package_filename",
    "require_linux_desktop_shell",
    "tree_fingerprint",
]
