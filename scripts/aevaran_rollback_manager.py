#!/usr/bin/env python3
"""
Rollback manager — switch active_release pointer only (Phase 7).

Rollback never deletes releases or modifies engine artifacts.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rollback_to(version: str, *, dry_run: bool = False) -> dict[str, object]:
    sys.path.insert(0, str(ROOT))
    from scripts.aevaran_installer_update_manager import _validate_target
    from scripts.update_channel_lib import (
        VERSION_REGISTRY_PATH,
        load_version_registry,
        stage_runtime_update_assets,
        utc_now_iso,
        write_json,
        write_registry_seal,
    )
    from scripts.update_channel_lib import canonical_update_channel, load_json

    registry = load_version_registry()
    releases = registry.get("releases") or {}
    if version not in releases:
        return {"ok": False, "errors": [f"release {version!r} not in registry"]}

    errors = _validate_target(registry, version)
    if errors:
        return {"ok": False, "errors": errors, "hard_stop": True}

    previous = registry.get("active_release")
    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "from": previous,
            "to": version,
        }

    registry["active_release"] = version
    if version not in registry.get("release_order", []):
        registry.setdefault("release_order", []).append(version)
    registry["rolled_back_at"] = utc_now_iso()
    registry["rolled_back_from"] = previous

    write_json(VERSION_REGISTRY_PATH, registry)
    write_registry_seal(registry)

    channel_path = ROOT / "contract" / "update" / "aevaran_update_channel.json"
    channel = load_json(channel_path) if channel_path.is_file() else canonical_update_channel()
    stage_runtime_update_assets(registry, channel)

    return {
        "ok": True,
        "from": previous,
        "to": version,
        "active_release": version,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Aevaran rollback manager")
    parser.add_argument("--to", required=True, help="Release version to activate")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    result = rollback_to(args.to, dry_run=args.dry_run)
    print(json.dumps(result, indent=2))
    if not result.get("ok"):
        print("\nROLLBACK_HARD_STOP", file=sys.stderr)
        return 1
    print("\nROLLBACK_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
