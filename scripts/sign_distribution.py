#!/usr/bin/env python3
"""Sign Aevaran distribution tree (Phase 6 — integrity seal only)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from scripts.distribution_lib import (
        DISTRIBUTION_OUT_DIR,
        SIGNATURE_PATH,
        build_distribution_signature,
        validate_certification_artifacts,
        write_json,
    )

    errors = validate_certification_artifacts()
    if errors:
        payload = {"error": "DISTRIBUTION_SIGN_FAILED", "details": errors}
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    manifest_dist = DISTRIBUTION_OUT_DIR / "aevaran_distribution_manifest.json"
    if not manifest_dist.is_file():
        payload = {
            "error": "DISTRIBUTION_SIGN_FAILED",
            "details": ["run build_aevaran_distribution.py first"],
        }
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    signature = build_distribution_signature()
    write_json(SIGNATURE_PATH, signature)
    print(f"Wrote {SIGNATURE_PATH}")
    print(json.dumps(signature, indent=2))
    print("\nDISTRIBUTION_SIGNED_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
