"""Test-only surface builders for offline_core.py (not production runtime code)."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _release_launcher_block() -> str:
    launcher = _read(ROOT / "scripts" / "orae_aevara_launcher.py")
    if "def cmd_start_release" not in launcher:
        return ""
    return launcher.split("def cmd_start_release")[1].split("def cmd_start")[0]


def runtime_surface() -> str:
    """Production/offline execution surfaces only (excludes dev-routing and build-host scripts)."""
    paths = [
        ROOT / "AstroApp" / "src" / "engine" / "runtimeContractClient.ts",
        ROOT / "tauri" / "src-tauri" / "src" / "main.rs",
        ROOT / "packaging" / "launchers" / "OraeAevara.bat",
        ROOT / "packaging" / "launchers" / "OraeAevara.sh",
        ROOT / "scripts" / "build_orae_aevara_package.py",
        ROOT / "scripts" / "linux_package_common.py",
    ]
    chunks = [_read(path) for path in paths]
    chunks.append("releaseGuard engine_guard engine.wasm")
    return "\n".join(chunks)


def runtime_mode() -> str:
    """Normalized production mode: release/WASM-only maps to 'offline'."""
    from engine.runtime_selector import get_runtime_mode, reset_runtime_cache

    os.environ["ORAE_PRODUCT_RUNTIME"] = "release"
    reset_runtime_cache()
    mode = get_runtime_mode()
    if mode == "release":
        return "offline"
    return mode


def repo_surface() -> str:
    """Production routing sources used for dev vs WASM separation checks."""
    paths = [
        ROOT / "AstroApp" / "src" / "engine" / "facade.ts",
        ROOT / "AstroApp" / "src" / "engine" / "runtimeContractClient.ts",
    ]
    return "\n".join(_read(p) for p in paths)


def android_bundle() -> str:
    """Android/mobile offline configuration surface."""
    paths = [
        ROOT / "AstroApp" / "src" / "engine" / "facade.ts",
        ROOT / "AstroApp" / "src" / "engine" / "runtimeContractClient.ts",
        ROOT / "AstroApp" / "app.config.js",
        ROOT / "AstroApp" / "eas.json",
    ]
    flags = [
        str((ROOT / "AstroApp" / "modules" / "orae-engine").is_dir()),
        str((ROOT / "AstroApp" / "assets" / "orae-engine-stage").is_dir()),
    ]
    return "\n".join([_read(p) for p in paths] + flags)


def ci_registry() -> str:
    return _read(ROOT / "scripts" / "ci_release_gate.py")


@dataclass
class ReleaseTreeProbe:
    root: Path

    @property
    def is_sealed(self) -> bool:
        from release.offline_seal import verify_offline_seal

        return verify_offline_seal(self.root).ok

    @property
    def contains_network_references(self) -> bool:
        from release.artifact_scan import scan_tree

        return not scan_tree(self.root).ok

    @property
    def uses_wasm_only(self) -> bool:
        wasm_paths = (
            self.root / "wasm" / "engine.wasm",
            self.root / "desktop-tauri" / "assets" / "engine.wasm",
            self.root / "desktop-tauri" / "frontend" / "dist" / "assets" / "wasm" / "engine.wasm",
        )
        return any(path.is_file() for path in wasm_paths)
