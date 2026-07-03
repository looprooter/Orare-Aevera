#!/usr/bin/env python3
"""Phase CLEAN-15 — artifact forensics entrypoint."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from artifact_forensics import main

if __name__ == "__main__":
    raise SystemExit(main())
