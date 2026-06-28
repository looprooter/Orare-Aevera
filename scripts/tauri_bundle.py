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
TAURI_DIR = ROOT / "tauri"
TAURI_SRC = TAURI_DIR / "src-tauri"
PRODUCT_VERSION = "1.0.1"

DESKTOP_TAURI_DIR = ROOT / "dist" / "desktop-tauri"
WINDOWS_EXE_NAME = "OraeAevara.exe"
UNIX_BIN_NAME = "OraeAevara"


def desktop_tauri_output_dir() -> Path:
    return DESKTOP_TAURI_DIR


def _run(cmd: list[str], *, cwd: Path | None = None) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd or ROOT, check=True)


def find_tauri_cargo_binary() -> Path | None:
    """Locate release `orae-aevara` binary from cargo build output."""
    target = TAURI_SRC / "target" / "release"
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
    bundle_root = TAURI_SRC / "target" / "release" / "bundle"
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


def resolve_tauri_release_binary(*, prefer_bundle: bool = True) -> Path | None:
    if prefer_bundle:
        bundled = find_tauri_bundle_binary()
        if bundled is not None:
            return bundled
    return find_tauri_cargo_binary()


def build_tauri_release(*, skip_npm: bool = False) -> Path:
    """
    Build Tauri desktop shell (developer/build host only).

    Requires Node.js + Rust toolchain on the build machine.
    """
    if not TAURI_DIR.is_dir():
        raise FileNotFoundError(f"missing Tauri project: {TAURI_DIR}")

    frontend = ROOT / "frontend" / "dist" / "index.html"
    if not frontend.is_file():
        raise FileNotFoundError(
            "frontend/dist missing — run scripts/build_static_frontend.py --runtime-mode release"
        )

    wasm_asset = frontend.parent / "assets" / "wasm" / "engine.wasm"
    if not wasm_asset.is_file():
        raise FileNotFoundError(
            "frontend/dist/assets/wasm/engine.wasm missing — rebuild static frontend (release)"
        )

    if not skip_npm:
        npm = shutil.which("npm")
        if not npm:
            raise RuntimeError("npm not found — required to build Tauri at release time")
        _run([npm, "install", "--no-audit", "--no-fund"], cwd=TAURI_DIR)

    npm = shutil.which("npm")
    if not npm:
        raise RuntimeError("npm not found")
    env = os.environ.copy()
    env["ORAE_PRODUCT_RUNTIME"] = "release"
    env["ORAE_PACKAGE_ROOT"] = str(ROOT)
    _run([npm, "run", "tauri:build"], cwd=TAURI_DIR)

    binary = resolve_tauri_release_binary()
    if binary is None:
        raise FileNotFoundError(
            "Tauri build completed but release binary not found under tauri/src-tauri/target/release"
        )
    return binary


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
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    src_binary = binary or resolve_tauri_release_binary()
    if src_binary is None:
        raise FileNotFoundError(
            "Tauri release binary missing — run scripts/build_tauri_release.py on a build host"
        )

    tauri_dir = out / "tauri"
    tauri_dir.mkdir(parents=True)
    dest_bin = tauri_dir / (WINDOWS_EXE_NAME if sys.platform == "win32" else UNIX_BIN_NAME)
    _copy_file(src_binary, dest_bin)
    if sys.platform != "win32":
        dest_bin.chmod(dest_bin.stat().st_mode | 0o111)

    frontend_src = ROOT / "frontend" / "dist"
    _copy_tree(frontend_src, out / "frontend" / "dist")

    assets = out / "assets"
    assets.mkdir(parents=True)
    wasm_src = ROOT / "dist" / "wasm" / "engine.wasm"
    if not wasm_src.is_file():
        wasm_src = ROOT / "AstroApp" / "assets" / "wasm" / "engine.wasm"
    if not wasm_src.is_file():
        raise FileNotFoundError("engine.wasm missing — run build_wasm_engine.py")
    _copy_file(wasm_src, assets / "engine.wasm")

    manifest_src = ROOT / "AstroApp" / "assets" / "wasmManifest.json"
    if manifest_src.is_file():
        _copy_file(manifest_src, assets / "wasmManifest.json")

    sys.path.insert(0, str(ROOT))
    from release.installer_assets import embed_installer_assets

    embed_installer_assets(out)

    (out / "OFFLINE_ONLY.flag").write_text(
        "offline_only=1\nengine_contract=v1\nruntime=wasm\n",
        encoding="utf-8",
    )

    print(f"Desktop Tauri tree -> {out.relative_to(ROOT)}")
    return out


def copy_desktop_tree_into(package_root: Path) -> None:
    """Copy staged desktop-tauri artifacts into an installer package root."""
    stage = desktop_tauri_output_dir()
    if not stage.is_dir():
        stage_desktop_tauri_tree()

    for name in ("tauri", "frontend", "assets", "release"):
        src = stage / name
        if src.exists():
            dest = package_root / name
            if src.is_dir():
                _copy_tree(src, dest)
            else:
                _copy_file(src, dest)

    offline_flag = stage / "OFFLINE_ONLY.flag"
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
    """
    Phase 26D.1 — validate a sealed desktop installer or staging tree.

    Asserts embedded Tauri + WASM layout and forbids runtime Python/api leakage.
    """
    errors = verify_desktop_tree(tree)

    forbidden_paths = (
        tree / "runtime" / "api",
        tree / "api",
        tree / "launcher" / "orae_aevara_launcher.py",
        tree / "runtime" / "python",
        tree / "runtime" / "venv",
        tree / "embedded_python",
    )
    for path in forbidden_paths:
        if path.exists():
            rel = path.relative_to(tree) if path.is_relative_to(tree) else path
            errors.append(f"sealed installer must not ship: {rel}")

    npm_markers = (tree / "tauri" / "package.json", tree / "tauri" / "node_modules")
    for marker in npm_markers:
        if marker.exists():
            rel = marker.relative_to(tree)
            errors.append(f"sealed installer must not ship dev Tauri sources: {rel}")

    return errors


def verify_desktop_tree(tree: Path) -> list[str]:
    """Return validation errors for a desktop-tauri or installer package tree."""
    errors: list[str] = []
    bin_name = WINDOWS_EXE_NAME if sys.platform == "win32" else UNIX_BIN_NAME
    binary = tree / "tauri" / bin_name
    if not binary.is_file():
        errors.append(f"missing bundled Tauri binary: tauri/{bin_name}")

    wasm_paths = (
        tree / "assets" / "engine.wasm",
        tree / "release" / "wasm" / "engine.wasm",
        tree / "frontend" / "dist" / "assets" / "wasm" / "engine.wasm",
    )
    if not any(p.is_file() for p in wasm_paths):
        errors.append("missing engine.wasm in package tree")

    frontend_index = tree / "frontend" / "dist" / "index.html"
    if not frontend_index.is_file():
        errors.append("missing frontend/dist/index.html")

    manifest = tree / "release" / "release_manifest.json"
    signature = tree / "release" / "signature.txt"
    offline = tree / "OFFLINE_ONLY.flag"
    offline_release = tree / "release" / "OFFLINE_ONLY.flag"
    if not manifest.is_file():
        errors.append("missing release_manifest.json")
    if not signature.is_file():
        errors.append("missing signature.txt")
    if not offline.is_file() and not offline_release.is_file():
        errors.append("missing OFFLINE_ONLY.flag")

    api_dir = tree / "runtime" / "api"
    if api_dir.is_dir():
        errors.append("runtime/api must not ship in sealed desktop installers")

    return errors
