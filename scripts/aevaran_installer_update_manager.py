#!/usr/bin/env python3
"""
Installer update manager — select certified releases only (Phase 7).

Never modifies engine logic, golden, or transport behavior.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _status(registry: dict[str, Any], installed: dict[str, Any]) -> dict[str, Any]:
    active_registry = registry.get("active_release")
    active_installed = installed.get("active_release")
    return {
        "registry_active_release": active_registry,
        "installed_active_release": active_installed,
        "update_available": active_registry != active_installed,
        "installed_releases": installed.get("installed_releases", []),
        "registry_releases": list((registry.get("releases") or {}).keys()),
    }


def _validate_target(registry: dict[str, Any], version: str) -> list[str]:
    sys.path.insert(0, str(ROOT))
    from scripts.update_channel_lib import validate_release_record

    releases = registry.get("releases") or {}
    if version not in releases:
        return [f"unknown release version: {version}"]
    return validate_release_record(version, releases[version])


def _apply(registry: dict[str, Any], version: str) -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from scripts.update_channel_lib import (
        INSTALLED_STATE_PATH,
        ROOT as UROOT,
        load_installed_state,
        stage_runtime_update_assets,
        utc_now_iso,
        write_installed_state,
    )
    from scripts.update_channel_lib import canonical_update_channel, load_json

    errors = _validate_target(registry, version)
    if errors:
        return {"ok": False, "errors": errors}

    record = registry["releases"][version]
    install_root = UROOT / "dist" / "install" / "releases" / version
    install_root.mkdir(parents=True, exist_ok=True)

    for field in (
        "certificate",
        "distribution",
        "distribution_manifest",
        "distribution_signature",
        "freeze_lock",
        "wasm_bundle",
    ):
        rel = record.get(field)
        if not rel:
            continue
        src = UROOT / rel
        if src.is_file():
            dest = install_root / Path(rel).name
            shutil.copy2(src, dest)

    installed = load_installed_state()
    installed_list = list(installed.get("installed_releases") or [])
    if version not in installed_list:
        installed_list.append(version)
    installed["active_release"] = version
    installed["installed_releases"] = installed_list
    installed["selected_at"] = utc_now_iso()
    installed["install_root"] = str(install_root.relative_to(UROOT))
    write_installed_state(installed)

    channel = canonical_update_channel()
    if (UROOT / "contract" / "update" / "aevaran_update_channel.json").is_file():
        channel = load_json(UROOT / "contract" / "update" / "aevaran_update_channel.json")
    stage_runtime_update_assets(registry, channel)

    return {
        "ok": True,
        "active_release": version,
        "install_root": str(install_root),
        "installed_state": str(INSTALLED_STATE_PATH),
    }


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from scripts.update_channel_lib import load_installed_state, load_version_registry

    parser = argparse.ArgumentParser(description="Aevaran installer update manager")
    parser.add_argument(
        "command",
        choices=["status", "check", "apply"],
        help="status|check|apply",
    )
    parser.add_argument("--version", help="Target release version for apply")
    args = parser.parse_args()

    registry = load_version_registry()
    installed = load_installed_state()

    if args.command == "status":
        print(json.dumps(_status(registry, installed), indent=2))
        return 0

    if args.command == "check":
        target = registry.get("active_release")
        errors = _validate_target(registry, target) if target else ["no active_release"]
        payload = {
            "target": target,
            "valid": len(errors) == 0,
            "errors": errors,
            **_status(registry, installed),
        }
        print(json.dumps(payload, indent=2))
        return 0 if payload["valid"] else 1

    if args.command == "apply":
        version = args.version or registry.get("active_release")
        if not version:
            print(json.dumps({"error": "no target version"}, indent=2), file=sys.stderr)
            return 1
        result = _apply(registry, version)
        print(json.dumps(result, indent=2))
        if not result.get("ok"):
            return 1
        print("\nINSTALLER_UPDATE_OK")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
