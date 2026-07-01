#!/usr/bin/env python3
"""Sync version registry hashes from certified artifacts (append-only governance)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from scripts.update_channel_lib import (
        UPDATE_CHANNEL_PATH,
        VERSION_REGISTRY_PATH,
        build_release_record,
        canonical_update_channel,
        load_version_registry,
        stage_runtime_update_assets,
        update_channel_hash,
        write_json,
        write_registry_seal,
    )

    channel = canonical_update_channel()
    write_json(UPDATE_CHANNEL_PATH, channel)

    registry = load_version_registry()
    active = registry.get("active_release")
    if not active:
        print("version registry missing active_release", file=sys.stderr)
        return 1

    record = build_release_record(active)
    releases = dict(registry.get("releases") or {})
    if active in releases:
        # Preserve registered_at if re-syncing same version
        if releases[active].get("registered_at"):
            record["registered_at"] = releases[active]["registered_at"]
    releases[active] = record
    registry["releases"] = releases
    if active not in registry.get("release_order", []):
        registry.setdefault("release_order", []).append(active)

    write_json(VERSION_REGISTRY_PATH, registry)
    write_registry_seal(registry)
    stage_runtime_update_assets(registry, channel)

    print(f"Synced registry for release {active}")
    print(f"  update_channel_hash: {update_channel_hash()[:16]}…")
    print("VERSION_REGISTRY_SYNC_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
