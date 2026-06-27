"""
Phase 20.5 — serve exported Expo static web UI from FastAPI.

Activated when ORAE_STATIC_FRONTEND_DIR points at a production export (e.g. frontend/dist).
API routes are registered before this mount and take precedence.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from starlette.staticfiles import StaticFiles


_UI_ROUTE_FILES = {
    "/": "index.html",
    "/observatory": "observatory.html",
    "/calendar": "calendar.html",
}


def static_frontend_dir() -> Path | None:
    raw = os.environ.get("ORAE_STATIC_FRONTEND_DIR", "").strip()
    if not raw:
        return None
    path = Path(raw).resolve()
    return path if path.is_dir() else None


def mount_static_ui(app: FastAPI) -> None:
    """Attach static UI routes when ORAE_STATIC_FRONTEND_DIR is configured."""
    root = static_frontend_dir()
    if root is None:
        return

    index = root / "index.html"
    if not index.is_file():
        return

    expo_assets = root / "_expo"
    if expo_assets.is_dir():
        app.mount("/_expo", StaticFiles(directory=expo_assets), name="orae_expo_static")

    for route, filename in _UI_ROUTE_FILES.items():
        html_path = root / filename

        def _make_handler(path: Path = html_path):
            async def _handler() -> FileResponse:
                if not path.is_file():
                    raise HTTPException(status_code=404, detail="UI page not found")
                return FileResponse(path)

            return _handler

        app.add_api_route(route, _make_handler(), methods=["GET"], include_in_schema=False)

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon() -> FileResponse:
        for name in ("favicon.ico", "favicon.png"):
            candidate = root / name
            if candidate.is_file():
                return FileResponse(candidate)
        raise HTTPException(status_code=404)
