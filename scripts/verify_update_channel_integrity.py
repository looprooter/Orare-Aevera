#!/usr/bin/env python3
"""Verify update channel and version registry integrity (Phase 7)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def verify_update_channel_integrity() -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from scripts.update_channel_lib import (
        REGISTRY_SEAL_PATH,
        UPDATE_CHANNEL_PATH,
        VERSION_REGISTRY_PATH,
        canonical_update_channel,
        load_json,
        load_version_registry,
        sha256_json,
        update_channel_hash,
        validate_release_record,
    )

    errors: list[str] = []

    if not UPDATE_CHANNEL_PATH.is_file():
        errors.append("aevaran_update_channel.json missing")
    else:
        channel = load_json(UPDATE_CHANNEL_PATH)
        if sha256_json(channel) != update_channel_hash():
            errors.append("update channel modified — must remain immutable")
        if channel.get("engine_contract_version") != "v1":
            errors.append("update channel engine_contract_version must be v1")
        if channel.get("update_strategy") != "append_only_versions":
            errors.append("update_strategy must be append_only_versions")

    if not VERSION_REGISTRY_PATH.is_file():
        errors.append("aevaran_version_registry.json missing")
        return _result(errors)

    registry = load_version_registry()
    active = registry.get("active_release")
    releases = registry.get("releases") or {}
    release_order = registry.get("release_order") or []

    if not active:
        errors.append("active_release missing")
    elif active not in releases:
        errors.append(f"active_release {active!r} not in releases")

    ordered = list(release_order)
    if sorted(ordered) != sorted(releases.keys()):
        errors.append("release_order must match releases keys")
    if len(ordered) != len(set(ordered)):
        errors.append("release_order contains duplicates")

    if REGISTRY_SEAL_PATH.is_file():
        seal = load_json(REGISTRY_SEAL_PATH)
        immutable = seal.get("immutable_release_hashes") or {}
        for version, entry in releases.items():
            if version in immutable and immutable[version] != sha256_json(entry):
                errors.append(f"release {version} modified — append-only violation")
        for version in immutable:
            if version not in releases:
                errors.append(f"sealed release {version} removed from registry")

    for version, record in releases.items():
        errors.extend(validate_release_record(version, record))

    return _result(errors)


def _result(errors: list[str]) -> dict[str, Any]:
    return {
        "update_channel_valid": len(errors) == 0,
        "errors": errors,
    }


def main() -> int:
    report = verify_update_channel_integrity()
    print(json.dumps(report, indent=2))
    if not report["update_channel_valid"]:
        print("\nUPDATE_CHANNEL_INTEGRITY_FAILED", file=sys.stderr)
        return 1
    print("\nUPDATE_CHANNEL_INTEGRITY_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
