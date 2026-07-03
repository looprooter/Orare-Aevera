"""Compatibility junctions/symlinks for legacy artifact paths (Phase CLEAN-18)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from buildlib.constants import ROOT
from buildlib.dist_layout import (
    ARTIFACT_DESKTOP,
    ARTIFACT_FRONTEND,
    ARTIFACT_WASM,
    COMPAT_DESKTOP,
    COMPAT_FRONTEND_DIST,
    COMPAT_WASM,
    ensure_dist_skeleton,
)


def _same_target(link: Path, target: Path) -> bool:
    try:
        return link.resolve() == target.resolve()
    except OSError:
        return False


def _remove_path(path: Path) -> None:
    if not path.exists() and not path.is_symlink():
        return
    if path.is_symlink():
        path.unlink()
        return
    if path.is_dir():
        try:
            path.unlink()
            return
        except OSError:
            shutil.rmtree(path)
        return
    path.unlink()


def _ensure_dir_link(link: Path, target: Path) -> bool:
    target.mkdir(parents=True, exist_ok=True)
    if link.exists() or link.is_symlink():
        if _same_target(link, target):
            return False
        _remove_path(link)
    link.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            check=True,
            capture_output=True,
        )
    else:
        link.symlink_to(target, target_is_directory=True)
    return True


def ensure_compat_links() -> list[str]:
    """Expose canonical artifact trees at legacy paths for Tauri config and runtime."""
    ensure_dist_skeleton()
    created: list[str] = []
    for link, target in (
        (COMPAT_WASM, ARTIFACT_WASM),
        (COMPAT_FRONTEND_DIST, ARTIFACT_FRONTEND),
        (COMPAT_DESKTOP, ARTIFACT_DESKTOP),
    ):
        if _ensure_dir_link(link, target):
            created.append(f"{link.relative_to(ROOT)} -> {target.relative_to(ROOT)}")
    return created
