"""Generate Phase 12.1 ELP parity audit artifacts."""

from __future__ import annotations

from COSMOLOGY.observatory.elp_parity import write_all_elp_audits


def main() -> None:
    for name, path in write_all_elp_audits().items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
