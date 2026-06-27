"""Phase 20.5 — static UI mount tests."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = ROOT / "frontend" / "dist"


@pytest.fixture
def static_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ORAE_STATIC_FRONTEND_DIR", str(STATIC_DIR))


@pytest.mark.skipif(not STATIC_DIR.is_dir(), reason="frontend/dist not built")
def test_static_frontend_dir_resolves(static_env: None) -> None:
    from api.static_ui import static_frontend_dir

    assert static_frontend_dir() == STATIC_DIR.resolve()


@pytest.mark.skipif(not STATIC_DIR.is_dir(), reason="frontend/dist not built")
def test_mount_registers_ui_routes(static_env: None) -> None:
    from fastapi import FastAPI

    from api.static_ui import mount_static_ui

    app = FastAPI()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    mount_static_ui(app)

    route_paths = []
    for route in app.routes:
        path = getattr(route, "path", None)
        if path:
            route_paths.append(path)

    assert "/health" in route_paths
    assert "/observatory" in route_paths
    assert "/calendar" in route_paths
    assert "/" in route_paths


def test_static_ui_inactive_without_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ORAE_STATIC_FRONTEND_DIR", raising=False)
    from api.static_ui import mount_static_ui, static_frontend_dir

    assert static_frontend_dir() is None
    app = __import__("fastapi").FastAPI()
    mount_static_ui(app)
    route_paths = [getattr(r, "path", "") for r in app.routes]
    assert "/observatory" not in route_paths
