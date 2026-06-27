"""Generate Phase 12.3 ELP scientific closure audit artifacts."""

from __future__ import annotations

from COSMOLOGY.observatory.elp_closure_audit import write_all_phase12_3_audits


def main() -> None:
    for name, path in write_all_phase12_3_audits().items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
