#!/usr/bin/env python3
"""Golden coverage generation — dev CLI wrapper around buildlib.golden_coverage."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate golden coverage report")
    parser.add_argument(
        "--write-golden",
        action="store_true",
        help="Write wasm/golden/canonical_outputs.json",
    )
    args = parser.parse_args()

    sys.path.insert(0, str(ROOT))
    from buildlib.golden_coverage import (
        GOLDEN_PATH,
        REPORT_PATH,
        generate_golden_outputs,
    )

    golden, report = generate_golden_outputs()
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {REPORT_PATH.relative_to(ROOT)}")

    if args.write_golden:
        GOLDEN_PATH.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN_PATH.write_text(json.dumps(golden, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Wrote {GOLDEN_PATH.relative_to(ROOT)} ({len(golden)} entries)")

    if not report["complete"]:
        missing = ", ".join(report["missing_ui_ops"])
        print(f"GOLDEN_COVERAGE_INCOMPLETE: {missing}", file=sys.stderr)
        return 1
    print("GOLDEN_COVERAGE_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
