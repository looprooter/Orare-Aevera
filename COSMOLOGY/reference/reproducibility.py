"""Build reproducibility manifest with registry hashes."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

from DATA.paths import paths


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_reproducibility_manifest() -> dict:
    const_path = paths.reference / "constants_registry.json"
    theory_path = paths.reference / "theory_registry.json"
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version,
        "platform": platform.platform(),
        "dependencies": {
            "runtime": "stdlib only (Core Engine)",
            "optional_api": "fastapi, uvicorn (see pyproject.toml [project.optional-dependencies])",
            "test": "pytest",
        },
        "astronomical_models": [
            "VSOP87B truncated",
            "Meeus Ch. 47 lunar",
            "IAU 2006 precession",
            "IAU 2000B nutation (77-term)",
        ],
        "constants_registry_sha256": _file_sha256(const_path) if const_path.exists() else None,
        "theory_registry_sha256": _file_sha256(theory_path) if theory_path.exists() else None,
        "accuracy_report_note": "Regenerate via scripts/generate_phase7_audit.py",
    }


def write_reproducibility_manifest() -> Path:
    paths.reference.mkdir(parents=True, exist_ok=True)
    path = paths.reference / "reproducibility_manifest.json"
    path.write_text(
        json.dumps(build_reproducibility_manifest(), indent=2) + "\n",
        encoding="utf-8",
    )
    return path
