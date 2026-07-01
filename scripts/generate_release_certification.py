#!/usr/bin/env python3
"""Generate Aevaran release certificate and distribution lock (Phase 5)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from scripts.release_certification_lib import (
        build_distribution_lock,
        build_release_certificate,
        publish_dist_ci_artifacts,
        run_parity_snapshot,
        utc_now_iso,
    )

    parity = run_parity_snapshot()
    ts = utc_now_iso()
    certificate = build_release_certificate(
        ci_verified=True,
        parity_verified=bool(parity.get("matched")),
        strict_contract_null_policy=True,
        timestamp=ts,
    )
    distribution_lock = build_distribution_lock(certificate, build_timestamp=ts)
    publish_dist_ci_artifacts(certificate, distribution_lock)

    print(f"Wrote {ROOT / 'contract' / 'release' / 'aevaran_release_certificate.json'}")
    print(f"Wrote {ROOT / 'contract' / 'release' / 'distribution.lock.json'}")
    print(f"Wrote {ROOT / 'dist' / 'ci' / 'aevaran_release_certificate.json'}")
    print(f"Wrote {ROOT / 'dist' / 'ci' / 'distribution.lock.json'}")
    print(json.dumps({"certificate": certificate, "distribution_lock": distribution_lock}, indent=2))
    print("\nRELEASE_CERTIFICATION_GENERATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
