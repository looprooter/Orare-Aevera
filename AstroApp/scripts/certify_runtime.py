#!/usr/bin/env python3
"""
OBS-3G2-C — Build-pipeline Runtime Bundle certification entry.

Invokes certifyRuntimeBundleRoot() via AstroApp/scripts/certify_runtime_build.ts.
Used by scripts/build/build_project.py after release.lock (Option A).

Distinct from repo-root scripts/certify_runtime.py (full OBS-3F suite gate).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ASTRO_APP = Path(__file__).resolve().parents[1]
SCRIPT = ASTRO_APP / "scripts" / "certify_runtime_build.ts"


def main() -> int:
    if not SCRIPT.is_file():
        print(f"Runtime Certification FAIL: missing {SCRIPT}", file=sys.stderr)
        return 1

    npx = shutil.which("npx")
    if not npx:
        print("Runtime Certification FAIL: npx not found on PATH", file=sys.stderr)
        return 1

    result = subprocess.run(
        [npx, "tsx", str(SCRIPT)],
        cwd=str(ASTRO_APP),
        check=False,
        shell=(sys.platform == "win32"),
    )
    return int(result.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
