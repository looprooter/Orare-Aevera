#!/usr/bin/env python3
"""Phase 5I — temporal provenance audit after epoch synchronization."""

from __future__ import annotations

import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.utils.constants import MAYAN_EPOCH
from buildlib.transport_constants_sync import export_transport_constants


def main() -> int:
    export_transport_constants(verify_only=True)
    manifest = __import__("json").loads(
        (ROOT / "wasm" / "generated" / "transport_constants.manifest.json").read_text(
            encoding="utf-8"
        )
    )
    transport_epoch_ms = manifest["constants"]["MAYAN_EPOCH_UNIX_MS"]["value"]

    now_utc = datetime.now(timezone.utc)
    t_cosmology = mayan_seconds_since_epoch(now_utc)
    utc_ms = now_utc.timestamp() * 1000.0
    t_transport = (utc_ms - transport_epoch_ms) / 1000.0
    delta = t_transport - t_cosmology

    print("=== Phase 5I Temporal Provenance Audit ===")
    print(f"MAYAN_EPOCH (COSMOLOGY): {MAYAN_EPOCH.isoformat()}")
    print(f"MAYAN_EPOCH_UNIX_MS (transport manifest): {transport_epoch_ms}")
    print(f"OS UTC instant: {now_utc.isoformat()}")
    print(f"t_cosmology: {t_cosmology:.6f}")
    print(f"t_transport: {t_transport:.6f}")
    print(f"delta (transport - cosmology): {delta:.6f} s")

    if abs(delta) > 0.001:
        print("FAIL: transport epoch drift detected")
        return 1

    print("PASS: COSMOLOGY and transport epoch agree")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
