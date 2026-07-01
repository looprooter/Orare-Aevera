"""
Phase 26D.1 — Tauri desktop bundle staging (build-time tooling only).

End-user installers contain a prebuilt Tauri binary + WASM frontend.
No npm/cargo/rust required at install or launch time.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from release.installer_seal import UNIX_BIN_NAME, WINDOWS_EXE_NAME  # noqa: E402
from release.frontend_provenance import (  # noqa: E402
    ProvenanceError,
    assert_embed_parity,
    copy_provenance_into_release,
    read_fpr,
    read_ter,
    ter_path,
    write_ter,
    needs_tauri_rebuild,
)

TAURI_DIR = ROOT / "tauri"
TAURI_SRC = TAURI_DIR / "src-tauri"
PRODUCT_VERSION = "1.0.1"

DESKTOP_TAURI_DIR = ROOT / "dist" / "desktop-tauri"


def tauri_cargo_target_dir() -> Path:
    """Canonical cargo target directory for Tauri (pinned during builds)."""
    return TAURI_SRC / "target"


def tauri_cargo_release_dir() -> Path:
    return tauri_cargo_target_dir() / "release"


def _resolve_npm() -> str:
    """Locate npm for the current OS (ignore Windows npm on WSL/Linux PATH)."""
    if sys.platform == "win32":
        found = shutil.which("npm") or shutil.which("npm.cmd")
        if found:
            return found
        raise RuntimeError("npm not found — required to build Tauri at release time")

    for name in ("npm", "npm.cmd"):
        found = shutil.which(name)
        if found and not found.replace("\\", "/").startswith("/mnt/c/"):
            return found
    raise RuntimeError(
        "npm not found in Linux PATH — install Node.js inside WSL (Windows npm is not usable)"
    )


def _tauri_build_env() -> dict[str, str]:
    env = os.environ.copy()
    env["ORAE_PRODUCT_RUNTIME"] = "release"
    env["ORAE_PACKAGE_ROOT"] = str(ROOT)
    # Pin cargo output so CI/sandbox hosts do not write to an ephemeral target dir.
    env["CARGO_TARGET_DIR"] = str(TAURI_SRC / "target")
    if sys.platform == "linux":
        path_entries = [
            entry
            for entry in env.get("PATH", "").split(":")
            if entry and not entry.startswith("/mnt/c/")
        ]
        env["PATH"] = ":".join(path_entries)
    return env


def _run(cmd: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd or ROOT, check=True, env=env or os.environ.copy())


def find_tauri_cargo_binary() -> Path | None:
    """Locate release `orae-aevara` binary from cargo build output."""
    target = tauri_cargo_release_dir()
    if sys.platform == "win32":
        candidates = [
            target / "orae-aevara.exe",
            target / "OraeAevara.exe",
        ]
    else:
        candidates = [
            target / "orae-aevara",
            target / "OraeAevara",
        ]
    for path in candidates:
        if path.is_file():
            return path
    return None


def find_tauri_bundle_binary() -> Path | None:
    """Locate binary inside Tauri bundle output (platform installers)."""
    bundle_root = tauri_cargo_release_dir() / "bundle"
    if not bundle_root.is_dir():
        return None
    if sys.platform == "win32":
        for pattern in ("**/orae-aevara.exe", "**/OraeAevara.exe"):
            matches = sorted(bundle_root.glob(pattern))
            if matches:
                return matches[0]
    elif sys.platform == "darwin":
        apps = sorted(bundle_root.glob("macos/*.app/Contents/MacOS/*"))
        for app_bin in apps:
            if app_bin.is_file() and os.access(app_bin, os.X_OK):
                return app_bin
    else:
        for pattern in ("**/orae-aevara", "**/OraeAevara"):
            matches = sorted(bundle_root.glob(pattern))
            for match in matches:
                if match.is_file() and os.access(match, os.X_OK):
                    return match
    return None


def resolve_tauri_release_binary(*, prefer_bundle: bool = False) -> Path | None:
    """Return the desktop shell executable (not the NSIS/MSI installer wrapper)."""
    cargo_bin = find_tauri_cargo_binary()
    if cargo_bin is not None:
        return cargo_bin
    if prefer_bundle:
        return find_tauri_bundle_binary()
    return None


def _frontend_dist_dir() -> Path:
    return ROOT / "frontend" / "dist"


def _compile_tauri_release(*, skip_npm: bool = False) -> None:
    """Run npm/tauri build only (no provenance gates)."""
    if not TAURI_DIR.is_dir():
        raise FileNotFoundError(f"missing Tauri project: {TAURI_DIR}")

    frontend = _frontend_dist_dir() / "index.html"
    if not frontend.is_file():
        raise FileNotFoundError(
            "frontend/dist missing — run scripts/build_static_frontend.py --runtime-mode release"
        )

    wasm_asset = frontend.parent / "assets" / "wasm" / "engine.wasm"
    if not wasm_asset.is_file():
        raise FileNotFoundError(
            "frontend/dist/assets/wasm/engine.wasm missing — rebuild static frontend (release)"
        )

    read_fpr(dist_dir=_frontend_dist_dir())

    if not skip_npm:
        npm = _resolve_npm()
        _run([npm, "install", "--no-audit", "--no-fund"], cwd=TAURI_DIR)

    npm = _resolve_npm()
    env = _tauri_build_env()
    _run(
        [npm, "--prefix", str(TAURI_DIR), "exec", "--", "tauri", "build"],
        cwd=TAURI_SRC,
        env=env,
    )


def ensure_tauri_provenance(*, stage_only: bool = False, skip_npm: bool = False) -> Path:
    """
    Guarantee Cargo binary embed matches current FPR.

    Rebuilds Tauri when required. Fails if --stage-only is set but rebuild is needed.
    """
    dist_dir = _frontend_dist_dir()
    fpr = read_fpr(dist_dir=dist_dir)
    exe = resolve_tauri_release_binary()
    ter_file = ter_path(tauri_cargo_release_dir())
    ter = None
    if ter_file.is_file():
        try:
            ter = read_ter(ter_file)
        except ProvenanceError:
            ter = None

    if needs_tauri_rebuild(fpr, ter, exe):
        if stage_only:
            raise ProvenanceError(
                "frontend export changed — Tauri rebuild required; "
                "remove --stage-only and run a full build_tauri_release"
            )
        _compile_tauri_release(skip_npm=skip_npm)
        exe = resolve_tauri_release_binary()
        if exe is None:
            release_dir = tauri_cargo_release_dir()
            raise FileNotFoundError(
                f"Tauri build completed but release binary not found under {release_dir.relative_to(ROOT)}"
            )
        fpr = read_fpr(dist_dir=dist_dir)
        write_ter(exe, fpr, cargo_release_dir=tauri_cargo_release_dir())
    elif exe is None:
        raise FileNotFoundError(
            "Tauri release binary missing — run scripts/build_tauri_release.py on a build host"
        )

    assert_embed_parity(dist_dir=dist_dir, exe_path=exe, ter_file=ter_path(tauri_cargo_release_dir()))
    from release.embedded_frontend_cert import assert_embedded_frontend_certified

    assert_embedded_frontend_certified(
        dist_dir=dist_dir,
        exe_path=exe,
        ter_file=ter_path(tauri_cargo_release_dir()),
    )
    return exe


def build_tauri_release(*, skip_npm: bool = False, stage_only: bool = False) -> Path:
    """
    Build or validate Tauri desktop shell with frontend embed provenance enforcement.
    """
    return ensure_tauri_provenance(stage_only=stage_only, skip_npm=skip_npm)


def _copy_file(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def _copy_tree(src: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)


def stage_desktop_tauri_tree(
    output_dir: Path | None = None,
    *,
    binary: Path | None = None,
    stage_only: bool = False,
) -> Path:
    """
    Stage authoritative desktop-tauri tree for installers and release tree.

    Layout::
        desktop-tauri/
          tauri/OraeAevara[.exe]
          frontend/dist/
          assets/engine.wasm
          assets/wasmManifest.json
          release/... (manifest, signature, offline flag)
    """
    out = (output_dir or desktop_tauri_output_dir()).resolve()

    dist_dir = _frontend_dist_dir()
    src_binary = binary or ensure_tauri_provenance(stage_only=stage_only)
    assert_embed_parity(
        dist_dir=dist_dir,
        exe_path=src_binary,
        ter_file=ter_path(tauri_cargo_release_dir()),
    )

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    if src_binary is None:
        raise FileNotFoundError(
            "Tauri release binary missing — run scripts/build_tauri_release.py on a build host"
        )

    tauri_dir = out / "tauri"
    tauri_dir.mkdir(parents=True)
    from release.installer_seal import UNIX_BIN_NAME, WINDOWS_EXE_NAME

    dest_bin = tauri_dir / (WINDOWS_EXE_NAME if sys.platform == "win32" else UNIX_BIN_NAME)
    _copy_file(src_binary, dest_bin)
    if sys.platform != "win32":
        dest_bin.chmod(dest_bin.stat().st_mode | 0o111)

    frontend_src = ROOT / "frontend" / "dist"
    _copy_tree(frontend_src, out / "frontend" / "dist")

    assets = out / "assets"
    assets.mkdir(parents=True)
    from release.embedded_frontend_cert import assert_embedded_frontend_certified, resolve_staged_paths
    from release.installer_assets import (
        assert_certified_wasm_matches_freeze_lock,
        assert_wasm_tree_matches_certified,
        copy_certified_wasm,
        embed_installer_assets,
        synchronize_package_wasm_metadata,
    )

    assert_certified_wasm_matches_freeze_lock()
    copy_certified_wasm(assets / "engine.wasm")

    manifest_src = ROOT / "AstroApp" / "assets" / "wasmManifest.json"
    if manifest_src.is_file():
        _copy_file(manifest_src, assets / "wasmManifest.json")

    sys.path.insert(0, str(ROOT))
    embed_installer_assets(out)
    synchronize_package_wasm_metadata(out)
    assert_wasm_tree_matches_certified(out)

    staged_dist, staged_exe, staged_ter = resolve_staged_paths(out)
    assert_embedded_frontend_certified(
        dist_dir=staged_dist,
        exe_path=staged_exe,
        ter_file=staged_ter,
        package_tree=out,
    )

    copy_provenance_into_release(
        out,
        dist_dir=dist_dir,
        cargo_release_dir=tauri_cargo_release_dir(),
    )

    (out / "OFFLINE_ONLY.flag").write_text(
        "offline_only=1\nengine_contract=v1\nruntime=wasm\n",
        encoding="utf-8",
    )

    print(f"Desktop Tauri tree -> {out.relative_to(ROOT)}")
    return out


def copy_desktop_tree_into(package_root: Path, *, stage: Path | None = None) -> None:
    """Copy staged desktop-tauri artifacts into an installer package root."""
    tree = stage or desktop_tauri_output_dir()
    if not tree.is_dir():
        stage_desktop_tauri_tree(output_dir=tree if stage else None)

    for name in ("tauri", "frontend", "assets", "release"):
        src = tree / name
        if src.exists():
            dest = package_root / name
            if src.is_dir():
                _copy_tree(src, dest)
            else:
                _copy_file(src, dest)

    offline_flag = tree / "OFFLINE_ONLY.flag"
    if offline_flag.is_file():
        _copy_file(offline_flag, package_root / "OFFLINE_ONLY.flag")


def bundled_tauri_binary(package_root: Path) -> Path | None:
    """Return packaged Tauri executable if present."""
    tauri_dir = package_root / "tauri"
    if sys.platform == "win32":
        candidate = tauri_dir / WINDOWS_EXE_NAME
    else:
        candidate = tauri_dir / UNIX_BIN_NAME
    return candidate if candidate.is_file() else None


def resolve_release_launch_binary(*, package_root: Path) -> Path | None:
    """
    Resolve Tauri binary for release launch (no npm/cargo at runtime).

    Search order: package tauri/ → dist/desktop-tauri → cargo/bundle output.
    """
    for root in (package_root, ROOT):
        found = bundled_tauri_binary(root)
        if found is not None:
            return found

    staged = desktop_tauri_output_dir() / "tauri" / (
        WINDOWS_EXE_NAME if sys.platform == "win32" else UNIX_BIN_NAME
    )
    if staged.is_file():
        return staged

    return resolve_tauri_release_binary()


def verify_installer_seal(tree: Path) -> list[str]:
    """Thin wrapper — authority: release/installer_seal.verify_installer_seal."""
    from release.installer_seal import verify_installer_seal as _verify

    return _verify(tree)


def verify_desktop_tree(tree: Path) -> list[str]:
    """Thin wrapper — authority: release/installer_seal.verify_desktop_tree."""
    from release.installer_seal import verify_desktop_tree as _verify

    return _verify(tree)


def desktop_tauri_output_dir() -> Path:
    from release.installer_config import desktop_tauri_output_dir as _dir

    return _dir()

