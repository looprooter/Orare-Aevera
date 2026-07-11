#!/usr/bin/env python3
"""OBS-3F — Poetry entrypoint for the unified runtime certification gate."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASTRO_APP = ROOT / "AstroApp"


def main() -> int:
    cmd = ["npm", "run", "certify-runtime", *sys.argv[1:]]
    result = subprocess.run(cmd, cwd=ASTRO_APP, shell=sys.platform == "win32")
    return int(result.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
