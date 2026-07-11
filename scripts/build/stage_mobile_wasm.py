#!/usr/bin/env python3
"""Stage WASM engine artifact for Expo mobile bundles (Phase 25.C5)."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from buildlib.dist_layout import ARTIFACT_WASM_ENGINE
from buildlib.file_copy import safe_copy2

SRC_WASM = ARTIFACT_WASM_ENGINE
GOLDEN_PATH = ROOT / "wasm" / "golden" / "canonical_outputs.json"
DEST_DIR = ROOT / "AstroApp" / "assets" / "wasm"
DEST_WASM = DEST_DIR / "engine.wasm"
MANIFEST = ROOT / "AstroApp" / "assets" / "wasmManifest.json"
ENGINE_VERSION = ROOT / "engine" / "engine_version.py"


def _read_engine_constants() -> dict[str, str | None]:
    text = ENGINE_VERSION.read_text(encoding="utf-8")
    contract = re.search(
        r'ENGINE_CONTRACT_VERSION\s*=\s*"([^"]+)"', text
    )
    wasm_version = re.search(r'WASM_ENGINE_VERSION\s*=\s*"([^"]+)"', text)
    sha = re.search(
        r'WASM_ENGINE_SHA256:\s*str\s*\|\s*None\s*=\s*"([^"]+)"', text
    )
    if not sha:
        sha = re.search(r'WASM_ENGINE_SHA256:\s*str\s*\|\s*None\s*=\s*None', text)
        sha_val = None
    else:
        sha_val = sha.group(1)
    return {
        "engine_contract_version": contract.group(1) if contract else "v1",
        "wasm_engine_version": wasm_version.group(1) if wasm_version else "1.0.0",
        "wasm_engine_sha256": sha_val,
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def stage(*, require_built: bool = True) -> Path:
    if not SRC_WASM.is_file():
        if require_built:
            raise FileNotFoundError(
                f"missing {SRC_WASM} — run: poetry run python scripts/build/build_wasm_engine.py"
            )
        print(f"warning: {SRC_WASM} missing — skipping copy")
        return DEST_WASM

    DEST_DIR.mkdir(parents=True, exist_ok=True)
    safe_copy2(SRC_WASM, DEST_WASM, skip_identical=False)
    digest = _sha256(DEST_WASM)

    constants = _read_engine_constants()
    if constants["wasm_engine_sha256"] and constants["wasm_engine_sha256"] != digest:
        print(
            f"warning: staged WASM hash {digest} != engine_version.py "
            f"{constants['wasm_engine_sha256']}"
        )

    manifest = {
        "contract_version": constants["engine_contract_version"],
        "wasm_engine_version": constants["wasm_engine_version"],
        "wasm_engine_sha256": digest,
        "artifact": "assets/wasm/engine.wasm",
        "entry_export": "engine_query",
    }
    if GOLDEN_PATH.is_file():
        golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
        if isinstance(golden, dict):
            manifest["golden_lookup_keys"] = sorted(golden.keys())
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"Staged WASM -> {DEST_WASM.relative_to(ROOT)} ({DEST_WASM.stat().st_size} bytes)")
    print(f"Manifest -> {MANIFEST.relative_to(ROOT)}")
    return DEST_WASM


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage mobile WASM engine asset")
    parser.add_argument(
        "--allow-missing",
        action="store_true",
        help="Do not fail when dist/artifacts/wasm/engine.wasm is absent",
    )
    args = parser.parse_args()
    try:
        stage(require_built=not args.allow_missing)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("MOBILE_WASM_STAGE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
