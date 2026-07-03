"""Generate Phase 13 COSMOLOGY scientific closure audit artifacts."""

from __future__ import annotations

from COSMOLOGY.observatory.cosmology_closure_audit import write_all_cosmology_closure_audits


def main() -> None:
    for name, path in write_all_cosmology_closure_audits().items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
