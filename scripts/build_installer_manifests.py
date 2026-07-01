#!/usr/bin/env python3
"""Build per-platform installer manifests (Phase 8 — packaging only)."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALLER_OUT = ROOT / "dist" / "installer"

PLATFORMS = {
    "ios": {"bundle_type": "expo", "engine_mode": "WASM_TRANSPORT"},
    "android": {"bundle_type": "expo", "engine_mode": "WASM_TRANSPORT"},
    "desktop": {"bundle_type": "tauri", "engine_mode": "WASM_TRANSPORT"},
    "web": {"bundle_type": "wasm", "engine_mode": "WASM_TRANSPORT"},
}


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from scripts.update_channel_lib import load_version_registry, sha256_file

    registry = load_version_registry()
    active = registry.get("active_release")
    if not active or active not in registry.get("releases", {}):
        print("invalid version registry active_release", file=sys.stderr)
        return 1

    record = registry["releases"][active]
    wasm_path = ROOT / str(record.get("wasm_bundle", "dist/wasm/engine.wasm"))

    INSTALLER_OUT.mkdir(parents=True, exist_ok=True)
    for platform, meta in PLATFORMS.items():
        out_dir = INSTALLER_OUT / platform
        out_dir.mkdir(parents=True, exist_ok=True)
        manifest = {
            "schema": "orae-installer-manifest/v1",
            "platform": platform,
            "bundle_type": meta["bundle_type"],
            "engine_mode": meta["engine_mode"],
            "active_release": active,
            "engine_contract_version": record.get("engine_contract_version", "v1"),
            "wasm_bundle_hash": record.get("wasm_bundle_hash"),
            "release_certificate_hash": record.get("certificate_hash"),
            "distribution_lock_hash": record.get("distribution_hash"),
            "distribution_manifest_hash": record.get("distribution_manifest_hash"),
            "freeze_lock_hash": record.get("freeze_lock_hash"),
            "golden_coverage_hash": record.get("golden_coverage_hash"),
            "wasm_bundle_path": str(record.get("wasm_bundle")),
            "wasm_bundle_bytes": wasm_path.stat().st_size if wasm_path.is_file() else None,
            "wasm_bundle_sha256_live": sha256_file(wasm_path) if wasm_path.is_file() else None,
            "built_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        }
        path = out_dir / "manifest.json"
        path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT)}")

    print("\nINSTALLER_MANIFESTS_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
