"""Runtime mode helpers for embedded engine (Phase 25.1)."""

from __future__ import annotations

import os

PRODUCT_VERSION = "3.0.0"


def product_runtime_mode() -> str:
    """Return ``dev`` or ``release`` from ORAE_PRODUCT_RUNTIME."""
    raw = os.environ.get("ORAE_PRODUCT_RUNTIME", "dev").strip().lower()
    return raw if raw in ("dev", "release") else "dev"


def get_health() -> dict[str, str]:
    return {"status": "ok", "version": PRODUCT_VERSION, "runtime": product_runtime_mode()}
