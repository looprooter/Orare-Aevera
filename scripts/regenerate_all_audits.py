"""Regenerate all DATA/audits artifacts from current Cosmology_v1 generators."""

from __future__ import annotations

import subprocess
import sys

GENERATORS = [
    "scripts/generate_phase6_audit.py",
    "scripts/generate_phase7_audit.py",
    "scripts/generate_phase9_audit.py",
    "scripts/generate_phase10_audit.py",
    "scripts/generate_phase11_audit.py",
    "scripts/generate_phase12_audit.py",
    "scripts/generate_phase12_1_audit.py",
    "scripts/generate_phase12_2_audit.py",
    "scripts/generate_phase12_25_audit.py",
    "scripts/generate_phase12_3_audit.py",
    "scripts/generate_phase12_5_audit.py",
    "scripts/generate_cosmology_closure_audit.py",
]


def main() -> None:
    env = {**dict(**{k: v for k, v in __import__("os").environ.items()}), "PYTHONPATH": "."}
    for script in GENERATORS:
        print(f"\n=== {script} ===")
        rc = subprocess.call([sys.executable, script], env=env)
        if rc != 0:
            raise SystemExit(rc)
    from COSMOLOGY.reference.validation_manifest import write_validation_manifest

    path = write_validation_manifest()
    print(f"\nvalidation_manifest.json: {path}")


if __name__ == "__main__":
    main()
