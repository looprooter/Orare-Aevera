"""Phase 26E.3 — CI gate stage orchestration (thin wrappers over release library)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from release.certification_report import build_certification_report, write_certification_artifacts
from release.installer_seal import InstallerSealResult, verify as verify_installer_seal
from release.offline_seal import SealCheckResult, verify_all_release_trees, verify_offline_seal
from release.release_tree import discover_release_version_roots
from release.reproducibility_verify import ReproducibilityResult, verify_release_reproducibility


@dataclass
class StageOutcome:
    name: str
    status: str  # PASS | FAIL | SKIPPED
    detail: str = ""


def _release_tree_ready_for_certification(release_root: Path) -> bool:
    if not (release_root / "wasm" / "engine.wasm").is_file():
        return False
    desktop = release_root / "desktop-tauri"
    if not desktop.is_dir():
        return False
    tauri_bin = desktop / "tauri" / "OraeAevara.exe"
    tauri_bin_unix = desktop / "tauri" / "OraeAevara"
    frontend = desktop / "frontend" / "dist" / "index.html"
    return frontend.is_file() and (tauri_bin.is_file() or tauri_bin_unix.is_file())


def run_installer_seal_stage() -> tuple[InstallerSealResult, StageOutcome]:
    result = verify_installer_seal()
    if not result.checked:
        if any("legacy staging" in warn for warn in result.warnings):
            detail = "legacy staging only — rebuild sealed installer"
        elif any("incomplete" in warn for warn in result.warnings):
            detail = "installer staging incomplete — rebuild sealed installer"
        else:
            detail = "no installer staging present"
        return result, StageOutcome("INSTALLER SEAL", "SKIPPED", detail)
    if result.errors:
        return result, StageOutcome("INSTALLER SEAL", "FAIL", result.errors[0])
    return result, StageOutcome("INSTALLER SEAL", "PASS")


def run_reproducibility_stage(*, include_wasm_parity: bool = False) -> tuple[ReproducibilityResult, StageOutcome]:
    result = verify_release_reproducibility(include_wasm_parity=include_wasm_parity)
    if result.ok:
        return result, StageOutcome("REPRODUCIBILITY", "PASS")
    detail = result.errors[0] if result.errors else "reproducibility check failed"
    return result, StageOutcome("REPRODUCIBILITY", "FAIL", detail)


def run_offline_seal_stage(*, strict: bool = False) -> tuple[SealCheckResult | None, StageOutcome]:
    roots = discover_release_version_roots()
    if not roots:
        if strict:
            return None, StageOutcome("OFFLINE SEAL (artifacts)", "FAIL", "dist/release/ not staged")
        return None, StageOutcome("OFFLINE SEAL (artifacts)", "SKIPPED", "dist/release/ not staged")

    if not any(_release_tree_ready_for_certification(root) for root in roots):
        return None, StageOutcome(
            "OFFLINE SEAL (artifacts)",
            "SKIPPED",
            "release tree incomplete — run stage_release_tree.py after sealed build",
        )

    offline = verify_all_release_trees()
    if offline.ok:
        return offline, StageOutcome("OFFLINE SEAL (artifacts)", "PASS")
    detail = offline.errors[0] if offline.errors else "offline seal failed"
    return offline, StageOutcome("OFFLINE SEAL (artifacts)", "FAIL", detail)


def run_offline_seal_for_root(release_root: Path | None = None) -> SealCheckResult:
    if release_root is not None:
        return verify_offline_seal(release_root)
    return verify_all_release_trees()


def write_certification_stage(
    *,
    offline: SealCheckResult | None = None,
    reproducibility: ReproducibilityResult | None = None,
    installer: InstallerSealResult | None = None,
) -> None:
    """Produce release_certification.json and RELEASE_REPORT.md (sole writer path)."""
    offline_result = offline or verify_all_release_trees()
    runtime_purity = not offline_result.forbidden_hits
    report = build_certification_report(
        offline=offline_result,
        reproducibility=reproducibility,
        runtime_purity_ok=runtime_purity,
        installer=installer,
    )
    json_path, md_path = write_certification_artifacts(report)
    from release.constants import ROOT

    print(f"Certification report -> {json_path.relative_to(ROOT)}")
    print(f"Release report -> {md_path.relative_to(ROOT)}")
