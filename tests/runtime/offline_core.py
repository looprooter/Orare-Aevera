"""
Offline Invariant Suite — Orae Aevara v1.0.1

Single canonical source of truth for all offline guarantees.

Replaces:
- test_offline_enforcement.py
- test_phase25_2_offline_guarantee.py
- test_phase26c_p0_universal_wasm.py
- platform-specific offline fragments (Android, transport, etc.)

Surface helpers live in offline_helpers.py (test-only, not production runtime).
Certification orchestration remains in tests/release/.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from engine.engine_version import ENGINE_CONTRACT_VERSION

from offline_helpers import (
    ReleaseTreeProbe,
    android_bundle,
    ci_registry,
    repo_surface,
    runtime_mode,
    runtime_surface,
)
from offline_helpers import _release_launcher_block

ROOT = Path(__file__).resolve().parents[2]

RELEASE_ENV = {
    "ORACLE_CALENDAR_MODE": "artifact",
    "ORAE_PRODUCT_RUNTIME": "release",
    "PYTHONPATH": str(ROOT),
}

FIXED_T = 631152000.0


def _engine_query(op: str) -> dict:
    if op == "health":
        payload = json.dumps({"operation": op})
    else:
        payload = json.dumps({"operation": op, "timestamp": FIXED_T})
    proc = subprocess.run(
        [sys.executable, "-m", "engine.query"],
        cwd=ROOT,
        env={**os.environ, **RELEASE_ENV},
        input=payload,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    body = json.loads(proc.stdout)
    assert body.get("ok"), body.get("error")
    return body["result"]


# ============================================================
# OFFLINE HTTP / NETWORK INVARIANTS
# ============================================================


def test_no_http_leaks() -> None:
    surface = runtime_surface()

    assert "http://" not in surface
    assert "https://" not in surface
    assert "127.0.0.1" not in surface
    assert "localhost" not in surface
    assert "ws://" not in surface
    assert "wss://" not in surface


def test_no_localhost_bindings() -> None:
    surface = runtime_surface()

    for binding in ("127.0.0.1", "0.0.0.0", "localhost"):
        assert binding not in surface


def test_release_guard_modules_present() -> None:
    """Guard modules reject network usage rather than relying on detection alone."""
    surface = runtime_surface()

    assert "engine_guard" in surface or "releaseGuard" in surface

    release_guard = ROOT / "AstroApp" / "src" / "engine" / "releaseGuard.ts"
    assert release_guard.is_file()
    assert "assertReleaseTransportAllowed" in release_guard.read_text(encoding="utf-8")

    engine_guard = (ROOT / "tauri" / "src-tauri" / "src" / "engine_guard.rs").read_text(
        encoding="utf-8"
    )
    assert "validate_engine_request" in engine_guard
    assert "engine_query" not in engine_guard


# ============================================================
# ENGINE EXECUTION MODE INVARIANTS
# ============================================================


def test_engine_offline_execution_mode() -> None:
    assert runtime_mode() == "offline"
    assert ENGINE_CONTRACT_VERSION == "v1"

    health = _engine_query("health")
    assert health["status"] == "ok"

    calendar_a = _engine_query("calendar.snapshot")
    calendar_b = _engine_query("calendar.snapshot")
    assert calendar_a == calendar_b

    live = _engine_query("cosmology.live")
    assert live["view_model"]["layer"] == "view_model"


def test_engine_wasm_only_execution() -> None:
    """Production must execute ONLY via WASM engine."""
    surface = runtime_surface()

    assert "engine.wasm" in surface
    assert "python -m engine.query" not in surface
    assert "uvicorn" not in surface
    assert "import fastapi" not in surface.lower()

    from engine.runtime_selector import get_runtime_engine, get_runtime_mode, reset_runtime_cache

    os.environ["ORAE_PRODUCT_RUNTIME"] = "release"
    reset_runtime_cache()
    runtime = get_runtime_engine()
    assert get_runtime_mode() == "release"
    assert runtime.transport_path == "wasm"

    assert not (ROOT / "AstroApp" / "src" / "engine" / "embeddedTransport.ts").is_file()
    assert not (ROOT / "AstroApp" / "modules" / "orae-engine").is_dir()

    main_rs = (ROOT / "tauri" / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")
    for token in ("engine.query", "Command::new", "python", "Stdio"):
        assert token not in main_rs


def test_no_fastapi_or_python_runtime_calls() -> None:
    surface = runtime_surface()

    for token in ("uvicorn", "flask", "http.server", "python -m engine.query"):
        assert token.lower() not in surface.lower()
    assert "import fastapi" not in surface.lower()

    release = _release_launcher_block()
    assert "uvicorn" not in release.lower()
    assert "_api_command" not in release

    blocked = f"""
import sys
sys.path.insert(0, r'{ROOT}')
sys.modules['fastapi'] = object()
from engine.entrypoint_guard import assert_release_engine_purity
try:
    assert_release_engine_purity()
    raise SystemExit(0)
except RuntimeError:
    raise SystemExit(42)
"""
    proc = subprocess.run(
        [sys.executable, "-c", blocked],
        env={**os.environ, **RELEASE_ENV},
        capture_output=True,
        text=True,
        timeout=130,
    )
    assert proc.returncode == 42


# ============================================================
# INSTALLER OFFLINE GUARANTEE
# ============================================================


def test_installer_offline_guarantee(release_tree: ReleaseTreeProbe) -> None:
    """Sealed installer must contain no runtime network surface."""
    assert release_tree.is_sealed is True
    assert release_tree.contains_network_references is False
    assert release_tree.uses_wasm_only is True

    sys.path.insert(0, str(ROOT / "tests" / "release"))
    from release_tree_fixtures import stage_minimal_release_tree

    from release.artifact_scan import scan_tree
    from release.offline_seal import verify_platform_assets

    with tempfile.TemporaryDirectory() as tmp:
        root = stage_minimal_release_tree(Path(tmp))
        leaked = root / "desktop-tauri" / "frontend" / "dist" / "assets" / "leak.js"
        leaked.write_text('const u = "http://127.0.0.1:8000/api";\n', encoding="utf-8")
        scan = scan_tree(root)
        assert scan.ok is False

    with tempfile.TemporaryDirectory() as tmp:
        root = stage_minimal_release_tree(Path(tmp))
        (root / "desktop-tauri" / "OFFLINE_ONLY.flag").unlink()
        (root / "desktop-tauri" / "release" / "OFFLINE_ONLY.flag").unlink()
        assets = verify_platform_assets(root)
        assert assets.ok is False


# ============================================================
# PLATFORM OFFLINE MATRIX
# ============================================================


def test_android_offline_mode() -> None:
    """Android must not include native engine bridges or network transport stubs."""
    bundle = android_bundle()

    assert "orae-engine" not in bundle.replace("orae-engine-stage", "")
    assert "http://" not in bundle
    assert "FastAPI" not in bundle

    script = ROOT / "scripts" / "verify_android_offline_mode.py"
    proc = subprocess.run(
        [sys.executable, str(script)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0 and "rebuild with" in proc.stdout.lower():
        pytest.skip("frontend/dist needs release rebuild")
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_transport_separation_files() -> None:
    """Dev transports must not appear in production surface."""
    surface = repo_surface()

    assert "embeddedTransport" not in surface
    assert "createEmbeddedEngine" not in surface
    assert "fetch(" not in surface

    assert not (ROOT / "AstroApp" / "src" / "engine" / "embeddedTransport.ts").is_file()
    assert not (ROOT / "AstroApp" / "modules" / "orae-engine").is_dir()

    dev = (ROOT / "AstroApp" / "src" / "engine" / "devTransport.ts").read_text(encoding="utf-8")
    client = (ROOT / "AstroApp" / "src" / "engine" / "runtimeContractClient.ts").read_text(encoding="utf-8")
    assert "DevHttpTransport" in dev
    assert "RuntimeContractClient" in client


# ============================================================
# CI REGISTRATION CHECK
# ============================================================


def test_ci_gate_runs_offline_core() -> None:
    """CI must register offline_core.py as the sole runtime offline authority."""
    registry = ci_registry()

    assert "offline_core.py" in registry
    assert "test_offline_enforcement.py" not in registry
    assert "test_phase25_2_offline_guarantee.py" not in registry
    assert "test_phase26c_p0_universal_wasm.py" not in registry
