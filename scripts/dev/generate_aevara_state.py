#!/usr/bin/env python3
"""Generate and lock Aevaran temporal state fingerprint (Phase 10.9G)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate contract/temporal/aevara_state.lock.json")
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Verify existing lock without rewriting",
    )
    args = parser.parse_args()

    sys.path.insert(0, str(ROOT))
    from buildlib.aevara_state import (
        LOCK_PATH,
        load_aevara_state_lock,
        verify_aevara_state,
        write_aevara_state_lock,
    )

    if args.verify_only:
        state = load_aevara_state_lock()
        errors = verify_aevara_state(state)
        if errors:
            for err in errors:
                print(f"  FAIL {err}", file=sys.stderr)
            print("\nAEAVARA_STATE_VERIFY_FAILED", file=sys.stderr)
            return 1
        print(f"  ok {LOCK_PATH.relative_to(ROOT)}")
        print(f"  fingerprint {state['temporal_fingerprint_sha256'][:16]}…")
        print("AEAVARA_STATE_VERIFY_OK")
        return 0

    state = write_aevara_state_lock()
    print(f"Wrote {LOCK_PATH.relative_to(ROOT)}")
    print(f"  temporal_fingerprint_sha256: {state['temporal_fingerprint_sha256'][:16]}…")
    print(f"  wasm_sha256:                 {state['wasm_sha256'][:16]}…")
    print("AEAVARA_STATE_GENERATED_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
