"""Phase CLEAN-11 — canonical Windows install root constants and guards."""

from __future__ import annotations

import re
from pathlib import Path

CANONICAL_INSTALL_ROOT = Path(r"C:\Program Files\Orae Aevara")
INSTALL_MANIFEST_FILENAME = "install_manifest.json"
CANONICAL_WASM_REL = Path("wasm") / "engine.wasm"

NON_CANONICAL_MARKERS = (
    r"dist[\\/]+test_install",
    r"dist[\\/]+desktop-tauri",
    r"dist[\\/]+oraeaevara_staging",
    r"dist[\\/]+OraeAevara_staging",
    r"[\\/]code[\\/].*[\\/]dist[\\/]",
)


def normalize_install_path(path: str | Path) -> str:
    text = str(path).replace("/", "\\").rstrip("\\")
    return text


def is_canonical_install_root(path: str | Path) -> bool:
    normalized = normalize_install_path(path).lower()
    canonical = normalize_install_path(CANONICAL_INSTALL_ROOT).lower()
    return normalized == canonical and "\\program files\\" in normalized


def is_non_canonical_install_root(path: str | Path) -> bool:
    if is_canonical_install_root(path):
        return False
    normalized = normalize_install_path(path).lower()
    for pattern in NON_CANONICAL_MARKERS:
        if re.search(pattern, normalized, flags=re.IGNORECASE):
            return True
    if "\\dist\\" in normalized and not is_canonical_install_root(path):
        return True
    return False


def assert_canonical_install_root(path: str | Path) -> Path:
    resolved = Path(normalize_install_path(path))
    if not is_canonical_install_root(resolved):
        raise RuntimeError(
            f"install root is not canonical: {resolved} (expected {CANONICAL_INSTALL_ROOT})"
        )
    return resolved


def canonical_wasm_path(install_root: str | Path) -> Path:
    return Path(normalize_install_path(install_root)) / CANONICAL_WASM_REL
