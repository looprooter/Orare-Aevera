"""Phase 26D.2 / 27B — certification report rendering (delegates authority to certification.py)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from release.certification import (
    VerificationFacts,
    collect_verification_facts,
    decide_certification,
    render_release_report_md,
    write_certification,
)
from release.installer_seal import InstallerSealResult
from release.offline_seal import SealCheckResult
from release.reproducibility_verify import ReproducibilityResult

from release.certification import release_certification_dir


def build_certification_report(
    *,
    offline: SealCheckResult | None = None,
    reproducibility: ReproducibilityResult | None = None,
    runtime_purity_ok: bool | None = None,
    installer: InstallerSealResult | None = None,
    skipped_checks: list[str] | None = None,
    pytest_passed: bool = True,
) -> dict[str, Any]:
    """Build certification record via release.certification (no local decision logic)."""
    del runtime_purity_ok, skipped_checks  # artifact scan derived from offline facts in 27B
    facts = collect_verification_facts(
        offline=offline,
        installer=installer,
        reproducibility=reproducibility,
    )
    return decide_certification(facts, pytest_passed=pytest_passed)


def write_certification_artifacts(
    report: dict[str, Any],
    *,
    output_dir: Path | None = None,
) -> tuple[Path, Path]:
    return write_certification(report, output_dir=output_dir)


__all__ = [
    "VerificationFacts",
    "build_certification_report",
    "release_certification_dir",
    "render_release_report_md",
    "write_certification_artifacts",
]
