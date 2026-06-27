"""Generate Phase 12.5 solar accuracy decomposition audit artifacts."""

from __future__ import annotations

from COSMOLOGY.observatory.solar_accuracy_audit import write_all_phase12_5_audits


def main() -> None:
    for name, path in write_all_phase12_5_audits().items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
