#!/usr/bin/env python3
"""Generate Phase 6 audit artifacts (accuracy, stability, manifests)."""

from __future__ import annotations

from COSMOLOGY.accuracy.error_budget import write_error_budget
from COSMOLOGY.accuracy.report import write_accuracy_artifacts
from COSMOLOGY.reference.reproducibility import write_reproducibility_manifest
from COSMOLOGY.stability.report import write_stability_report


def main() -> None:
    paths = write_accuracy_artifacts()
    for label, path in paths.items():
        print(f"Wrote {label}: {path}")
    eb = write_error_budget()
    print(f"Wrote error_budget: {eb}")
    stab = write_stability_report()
    print(f"Wrote stability: {stab}")
    repro = write_reproducibility_manifest()
    print(f"Wrote reproducibility: {repro}")


if __name__ == "__main__":
    main()
