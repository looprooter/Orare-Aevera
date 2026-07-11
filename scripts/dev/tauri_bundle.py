"""Launcher shim — re-exports build tauri helpers (OBS-3G2-A)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

WINDOWS_EXE_NAME = "OraeAevara.exe"
UNIX_BIN_NAME = "OraeAevara"

_BUILD_MODULE = Path(__file__).resolve().parents[1] / "build" / "tauri_bundle.py"
_spec = importlib.util.spec_from_file_location("_build_tauri_bundle", _BUILD_MODULE)
assert _spec is not None and _spec.loader is not None
_build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_build)

resolve_release_launch_binary = _build.resolve_release_launch_binary

__all__ = ["UNIX_BIN_NAME", "WINDOWS_EXE_NAME", "resolve_release_launch_binary"]
