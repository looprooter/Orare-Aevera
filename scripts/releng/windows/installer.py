"""Windows installer packaging from a Release Snapshot (REL-2B.2).

Backend: Inno Setup 6 (ISCC)
--------------------------------
Chosen because:
- Prior Orae V1 used Inno (archived); ISCC is present on this host
- Least invasive for a solo project (scripted, mature UX)
- Architecture stays installer-agnostic: staging comes from
  releng.windows.portable.stage_portable_tree; only the outer
  compressor/wrapper is Inno-specific
- Future Authenticode (REL-1E) can sign the produced Setup .exe

Rejected for now:
- NSIS — more customizable, more low-level than needed
- MSI/WiX — enterprise-friendly; defer until enterprise deployment matters

External dependency:
- Inno Setup 6+ (`ISCC.exe`)

Does not rebuild science, call BUILD_GRAPH, modify portable ZIP, or sign.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable, Sequence

from buildlib.constants import ROOT
from releng.common.lifecycle import PackagingResult, run_packaging
from releng.common.paths import packages_dir
from releng.common.snapshot import SnapshotView
from releng.common.validation import PackagingGateError
from releng.windows.portable import stage_portable_tree

BUILDER_IDENTITY: dict[str, str] = {
    "name": "build_windows_release.py",
    "module": "releng.windows.installer",
    "package_format": "installer",
    "installer_backend": "inno_setup_6",
}

PLATFORM = "windows"

ICON_SEED = ROOT / "packaging" / "windows" / "OraeAevara.ico"


class WindowsInstallerError(PackagingGateError):
    """Windows installer packaging failure."""


CompileFn = Callable[[Path, Path], None]


def package_filename(product_version: str) -> str:
    version = str(product_version).strip()
    if not version:
        raise WindowsInstallerError("product version missing from snapshot")
    return f"OraeAevara-{version}-windows-installer.exe"


def _default_iscc_candidates() -> list[Path]:
    candidates: list[Path] = []
    pf86 = os.environ.get("ProgramFiles(x86)")
    if pf86:
        candidates.append(Path(pf86) / "Inno Setup 6" / "ISCC.exe")
    pf = os.environ.get("ProgramFiles")
    if pf:
        candidates.append(Path(pf) / "Inno Setup 6" / "ISCC.exe")
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(Path(local) / "Programs" / "Inno Setup 6" / "ISCC.exe")
    candidates.append(Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"))
    return candidates


def find_iscc(*, extra: Sequence[Path] | None = None) -> Path:
    """Locate Inno Setup compiler. Fail closed if missing."""
    candidates: list[Path] = []
    env = os.environ.get("ORAE_ISCC") or os.environ.get("ISCC")
    if env:
        candidates.append(Path(env))
    which = shutil.which("ISCC") or shutil.which("iscc")
    if which:
        candidates.append(Path(which))
    candidates.extend(_default_iscc_candidates())
    if extra:
        candidates.extend(extra)

    seen: set[str] = set()
    for path in candidates:
        key = str(path)
        if not path or key in seen:
            continue
        seen.add(key)
        if path.is_file():
            return path.resolve()

    raise WindowsInstallerError(
        "Inno Setup compiler (ISCC.exe) not found.\n"
        "Install Inno Setup 6+ or set ORAE_ISCC to ISCC.exe.\n"
        "REL-2B.2 installer backend requires ISCC; portable ZIP does not."
    )


def build_windows_installer(
    snapshot_id: str,
    *,
    snapshot_manifest_path: Path | None = None,
    require_certified: bool = True,
    output_dir: Path | None = None,
    force: bool = False,
    iscc_path: Path | None = None,
    compile_fn: CompileFn | None = None,
) -> PackagingResult:
    """Consume a Release Snapshot and emit a Windows installer + package manifest."""

    def _package(snapshot: SnapshotView) -> Path:
        return create_installer(
            snapshot,
            output_dir=output_dir,
            force=force,
            iscc_path=iscc_path,
            compile_fn=compile_fn,
        )

    return run_packaging(
        snapshot_id,
        PLATFORM,
        _package,
        BUILDER_IDENTITY,
        require_certified=require_certified,
        snapshot_manifest_path=snapshot_manifest_path,
    )


def create_installer(
    snapshot: SnapshotView,
    *,
    output_dir: Path | None = None,
    force: bool = False,
    iscc_path: Path | None = None,
    compile_fn: CompileFn | None = None,
) -> Path:
    """Stage snapshot artifacts and compile an Inno Setup installer."""
    out_dir = output_dir if output_dir is not None else packages_dir(PLATFORM)
    out_dir.mkdir(parents=True, exist_ok=True)

    exe_name = package_filename(snapshot.product_version)
    exe_path = out_dir / exe_name
    if exe_path.exists():
        if not force:
            raise WindowsInstallerError(
                f"Package output already exists (refuse overwrite): {exe_path}\n"
                "Pass force=True / --force to replace explicitly."
            )
        exe_path.unlink()

    compiler = compile_fn
    if compiler is None:
        iscc = iscc_path if iscc_path is not None else find_iscc()

        def _compile(script: Path, _output: Path) -> None:
            _run_iscc(iscc, script)

        compiler = _compile

    with tempfile.TemporaryDirectory(prefix="orae-windows-installer-") as tmp:
        work = Path(tmp)
        app_root = stage_portable_tree(snapshot, work)
        output_basename = (
            exe_name[:-4] if exe_name.lower().endswith(".exe") else exe_name
        )
        script = work / "OraeAevara.iss"
        script.write_text(
            render_inno_script(
                snapshot=snapshot,
                app_root=app_root,
                output_dir=out_dir,
                output_basename=output_basename,
                icon_path=ICON_SEED if ICON_SEED.is_file() else None,
            ),
            encoding="utf-8",
            newline="\r\n",
        )
        compiler(script, exe_path)

    if not exe_path.is_file():
        raise WindowsInstallerError(
            f"Installer compiler did not produce expected output: {exe_path}"
        )
    return exe_path


def render_inno_script(
    *,
    snapshot: SnapshotView,
    app_root: Path,
    output_dir: Path,
    output_basename: str,
    icon_path: Path | None,
) -> str:
    """Render a minimal Inno Setup script over the staged OraeAevara tree."""
    version = _sanitize_version(snapshot.product_version)
    staging = _win_path(app_root.resolve())
    out = _win_path(output_dir.resolve())
    basen = _sanitize_basename(output_basename)
    snap = snapshot.snapshot_id

    lines = [
        "; Orae Aevara — REL-2B.2 Windows installer (Inno Setup 6)",
        "; Generated by releng.windows.installer — not a science authority.",
        f"; Snapshot: {snap}",
        "; Unsigned development package until REL-1E signing exists.",
        "",
        "[Setup]",
        "AppId={{B4E8F2A1-9C3D-4F6E-A1B2-3D4E5F607182}",
        "AppName=Orae Aevara",
        f"AppVersion={version}",
        f"AppVerName=Orae Aevara v{version}",
        "AppPublisher=Orae Aevara Project",
        r"DefaultDirName={autopf}\Orae Aevara",
        "DefaultGroupName=Orae Aevara",
        "DisableProgramGroupPage=yes",
        f"OutputDir={out}",
        f"OutputBaseFilename={basen}",
    ]
    if icon_path is not None and icon_path.is_file():
        lines.append(f"SetupIconFile={_win_path(icon_path.resolve())}")
    lines.extend(
        [
            "Compression=lzma2",
            "SolidCompression=yes",
            "WizardStyle=modern",
            "PrivilegesRequired=lowest",
            "ArchitecturesAllowed=x64compatible",
            "ArchitecturesInstallIn64BitMode=x64compatible",
            r"UninstallDisplayIcon={app}\OraeAevara.exe",
            f"VersionInfoVersion={version}.0",
            "VersionInfoProductName=Orae Aevara",
            f"VersionInfoProductVersion={version}",
            "VersionInfoDescription=Orae Aevara Windows installer (snapshot-bound, unsigned)",
            "",
            "[Languages]",
            'Name: "english"; MessagesFile: "compiler:Default.isl"',
            "",
            "[Tasks]",
            'Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; '
            'GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked',
            "",
            "[Files]",
            f'Source: "{staging}\\*"; DestDir: "{{app}}"; '
            "Flags: ignoreversion recursesubdirs createallsubdirs",
            "",
            "[Icons]",
            r'Name: "{group}\Orae Aevara"; Filename: "{app}\OraeAevara.exe"',
            r'Name: "{autodesktop}\Orae Aevara"; Filename: "{app}\OraeAevara.exe"; '
            "Tasks: desktopicon",
            r'Name: "{group}\{cm:UninstallProgram,Orae Aevara}"; Filename: "{uninstallexe}"',
            "",
            "[Run]",
            r'Filename: "{app}\OraeAevara.exe"; Description: "Launch Orae Aevara"; '
            "Flags: nowait postinstall skipifsilent unchecked",
            "",
        ]
    )
    return "\n".join(lines)


def _run_iscc(iscc: Path, script: Path) -> None:
    try:
        completed = subprocess.run(
            [str(iscc), str(script)],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        raise WindowsInstallerError(f"Failed to execute ISCC: {exc}") from exc

    if completed.returncode != 0:
        raise WindowsInstallerError(
            "Inno Setup compilation failed.\n"
            f"ISCC: {iscc}\n"
            f"script: {script}\n"
            f"exit: {completed.returncode}\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}"
        )


def _win_path(path: Path) -> str:
    return str(path).replace("/", "\\")


def _sanitize_version(version: str) -> str:
    text = str(version).strip()
    if not text or any(ch in text for ch in ';"\n\r'):
        raise WindowsInstallerError(f"Invalid product version for installer: {version!r}")
    return text


def _sanitize_basename(name: str) -> str:
    text = str(name).strip()
    if not text or any(ch in text for ch in ';"/\\\n\r'):
        raise WindowsInstallerError(f"Invalid installer basename: {name!r}")
    return text
