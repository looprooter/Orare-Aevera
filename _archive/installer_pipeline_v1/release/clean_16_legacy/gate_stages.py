"""Phase 26E.3 / 27D — verification stage runners (fact producers only)."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from release.artifact_contract import validate_release_bundle
from release.artifact_scan import scan_tree
from release.constants import ROOT
from release.installer_seal import InstallerSealResult, seal_installers, verify as verify_installer_seal
from release.manifest_verify import verify_release_tree_integrity
from release.offline_seal import SealCheckResult, verify_all_release_trees, verify_offline_seal
from release.release_tree import discover_release_version_roots
from release.reproducibility_verify import ReproducibilityResult, verify_release_reproducibility
from release.wasmtime_guard import require_wasmtime

SEALED_BUILD_STAGES = (
    "build_wasm",
    "build_frontend",
    "seal_installers",
    "run_reproducibility",
    "scan_artifacts",
    "final_certification",
)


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


def _run_script(relative: str, *args: str) -> tuple[int, str]:
    cmd = [sys.executable, str(ROOT / "scripts" / relative), *args]
    print("+", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, output


def run_build_wasm_stage() -> StageOutcome:
    code, output = _run_script("build_wasm_engine.py")
    if code == 0:
        return StageOutcome("build_wasm", "PASS")
    tail = output.strip().splitlines()[-1] if output.strip() else f"exit {code}"
    return StageOutcome("build_wasm", "FAIL", tail)


def run_build_frontend_stage() -> StageOutcome:
    code, output = _run_script("build_static_frontend.py", "--runtime-mode", "release")
    if code == 0:
        return StageOutcome("build_frontend", "PASS")
    tail = output.strip().splitlines()[-1] if output.strip() else f"exit {code}"
    return StageOutcome("build_frontend", "FAIL", tail)


def run_seal_installers_stage(*, sealed: bool = False) -> tuple[InstallerSealResult, StageOutcome]:
    if sealed:
        result = seal_installers()
        if result.ok and result.sealed:
            detail = f"platforms={','.join(result.platforms)}"
            if result.seal_record_path:
                detail += f" -> {result.seal_record_path.relative_to(ROOT)}"
            return result, StageOutcome("seal_installers", "PASS", detail)
        detail = result.errors[0] if result.errors else "installer seal failed"
        return result, StageOutcome("seal_installers", "FAIL", detail)

    result = verify_installer_seal()
    if not result.checked:
        if any("legacy staging" in warn for warn in result.warnings):
            detail = "legacy staging only — rebuild sealed installer"
        elif any("incomplete" in warn for warn in result.warnings):
            detail = "installer staging incomplete — rebuild sealed installer"
        else:
            detail = "no installer staging present"
        return result, StageOutcome("seal_installers", "FAIL", detail)
    if result.errors:
        return result, StageOutcome("seal_installers", "FAIL", result.errors[0])
    return result, StageOutcome("seal_installers", "PASS")


def run_installer_seal_stage(*, sealed: bool = False) -> tuple[InstallerSealResult, StageOutcome]:
    """Backward-compatible alias for CI gate installer stage."""
    return run_seal_installers_stage(sealed=sealed)


def run_reproducibility_stage(
    *,
    include_wasm_parity: bool = False,
    require_wasmtime: bool = False,
) -> tuple[ReproducibilityResult, StageOutcome]:
    if require_wasmtime:
        try:
            from release.wasmtime_guard import require_wasmtime as _require

            _require(context="run_reproducibility")
        except RuntimeError as exc:
            result = ReproducibilityResult(ok=False, errors=[str(exc)])
            return result, StageOutcome("run_reproducibility", "FAIL", str(exc))

    result = verify_release_reproducibility(
        include_wasm_parity=include_wasm_parity or require_wasmtime,
        require_wasmtime=require_wasmtime,
    )
    if result.ok:
        return result, StageOutcome("run_reproducibility", "PASS")
    detail = result.errors[0] if result.errors else "reproducibility check failed"
    return result, StageOutcome("run_reproducibility", "FAIL", detail)


def run_scan_artifacts_stage() -> tuple[SealCheckResult | None, StageOutcome]:
    roots = discover_release_version_roots()
    if not roots:
        return None, StageOutcome("scan_artifacts", "FAIL", "dist/release/ not staged")

    if not any(_release_tree_ready_for_certification(root) for root in roots):
        return None, StageOutcome(
            "scan_artifacts",
            "FAIL",
            "release tree incomplete — run stage_release_tree.py after sealed build",
        )

    offline = verify_all_release_trees()
    contract = validate_release_bundle(roots[0])
    scan = scan_tree(roots[0])

    errors: list[str] = []
    errors.extend(offline.errors)
    errors.extend(contract.errors)
    errors.extend(scan.forbidden_hits)

    if errors:
        return offline, StageOutcome("scan_artifacts", "FAIL", errors[0])

    manifest = verify_release_tree_integrity(roots[0])
    if not manifest.ok:
        return offline, StageOutcome("scan_artifacts", "FAIL", manifest.errors[0])

    if offline.ok:
        return offline, StageOutcome("scan_artifacts", "PASS")
    detail = offline.errors[0] if offline.errors else "artifact scan failed"
    return offline, StageOutcome("scan_artifacts", "FAIL", detail)


def run_offline_seal_stage(*, strict: bool = False) -> tuple[SealCheckResult | None, StageOutcome]:
    del strict
    return run_scan_artifacts_stage()


def run_offline_seal_for_root(release_root: Path | None = None) -> SealCheckResult:
    if release_root is not None:
        return verify_offline_seal(release_root)
    return verify_all_release_trees()


def run_sealed_build_stages() -> tuple[list[StageOutcome], dict[str, object]]:
    """
    Execute 27D sealed pipeline stages (verification after build_release_all).
    Returns stage outcomes and fact objects for certification.
    """
    outcomes: list[StageOutcome] = []

    try:
        require_wasmtime(context="sealed build pipeline")
    except RuntimeError as exc:
        outcomes.append(StageOutcome("build_wasm", "FAIL", str(exc)))
        return outcomes, {}

    wasm = run_build_wasm_stage()
    outcomes.append(wasm)
    if wasm.status == "FAIL":
        return outcomes, {}

    frontend = run_build_frontend_stage()
    outcomes.append(frontend)
    if frontend.status == "FAIL":
        return outcomes, {}

    code, _ = _run_script("stage_release_tree.py")
    outcomes.append(StageOutcome("stage_release_tree", "PASS" if code == 0 else "FAIL"))
    if code != 0:
        return outcomes, {}

    installer_result, installer_stage = run_seal_installers_stage(sealed=True)
    outcomes.append(installer_stage)

    repro_result, repro_stage = run_reproducibility_stage(
        include_wasm_parity=True,
        require_wasmtime=True,
    )
    outcomes.append(repro_stage)

    offline_result, scan_stage = run_scan_artifacts_stage()
    outcomes.append(scan_stage)

    facts = {
        "installer": installer_result,
        "reproducibility": repro_result,
        "offline": offline_result,
    }
    return outcomes, facts
