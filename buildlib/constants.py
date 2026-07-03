"""Release manifest constants (Phase 25.C6)."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST_MANIFEST = ROOT / "dist" / "release_manifest.json"
SIGNATURE_PREFIX = "ORAE-AEVARA-SIGNATURE-V1:"


def product_release_version() -> str:
    app_json = ROOT / "AstroApp" / "app.json"
    if app_json.is_file():
        version = json.loads(app_json.read_text(encoding="utf-8"))["expo"]["version"]
        return str(version)
    return "1.0.1"


def release_tree_root(version: str | None = None) -> Path:
    ver = version or product_release_version()
    return ROOT / "dist" / "release" / f"v{ver}"


def read_engine_version_constants() -> dict[str, str | bool | None]:
    text = (ROOT / "engine" / "engine_version.py").read_text(encoding="utf-8")

    def _str(name: str, default: str | None = None) -> str | None:
        match = re.search(rf'{name}\s*=\s*"([^"]+)"', text)
        return match.group(1) if match else default

    frozen_match = re.search(r"RELEASE_FROZEN\s*=\s*(True|False)", text)
    sha_match = re.search(
        r'WASM_ENGINE_SHA256:\s*str\s*\|\s*None\s*=\s*"([^"]+)"', text
    )
    if not sha_match:
        sha_match = re.search(r"WASM_ENGINE_SHA256:\s*str\s*\|\s*None\s*=\s*None", text)
        sha_val = None
    else:
        sha_val = sha_match.group(1)

    return {
        "engine_contract_version": _str("ENGINE_CONTRACT_VERSION", "v1"),
        "engine_implementation_version": _str("ENGINE_IMPLEMENTATION_VERSION", "3.0.0"),
        "wasm_engine_version": _str("WASM_ENGINE_VERSION", "1.0.0"),
        "calendar_artifact_id": _str("CERTIFIED_ARTIFACT_ID", "calendar_v1-1-1"),
        "product_release_version": _str("PRODUCT_RELEASE_VERSION") or product_release_version(),
        "release_frozen": bool(frozen_match and frozen_match.group(1) == "True"),
        "wasm_engine_sha256_registered": sha_val,
    }
