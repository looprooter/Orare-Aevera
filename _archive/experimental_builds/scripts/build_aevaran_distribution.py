#!/usr/bin/env python3
"""Build cross-platform Aevaran distribution bundles (Phase 6 — packaging only)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from scripts.distribution_lib import (
        DISTRIBUTION_OUT_DIR,
        MANIFEST_PATH,
        build_distribution_manifest,
        build_platform_bundles,
        validate_certification_artifacts,
        write_json,
    )

    errors = validate_certification_artifacts()
    if errors:
        payload = {
            "error": "DISTRIBUTION_BUILD_FAILED",
            "details": errors,
        }
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    manifest = build_distribution_manifest()
    write_json(MANIFEST_PATH, manifest)
    bundles = build_platform_bundles(manifest)

    print(f"Wrote {MANIFEST_PATH}")
    print(f"Wrote {DISTRIBUTION_OUT_DIR / 'aevaran_distribution_manifest.json'}")
    for platform, path in bundles.items():
        print(f"  bundle: {platform} -> {path.relative_to(ROOT)}")

    print("\nDISTRIBUTION_BUILD_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
