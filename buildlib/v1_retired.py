"""Installer Pipeline V1 retirement guard — Phase CLEAN-14."""

from __future__ import annotations

ARCHIVE_ROOT = "_archive/installer_pipeline_v1"
RETIREMENT_DOC = f"{ARCHIVE_ROOT}/V1_RETIREMENT.md"


class InstallerPipelineV1RetiredError(RuntimeError):
    """Raised when retired V1 installer tooling is invoked."""


def retire_message(component: str) -> str:
    return (
        f"Installer Pipeline V1 is retired: {component}\n"
        f"  Archived implementation: {ARCHIVE_ROOT}/\n"
        f"  Documentation: {RETIREMENT_DOC}\n"
        f"  Active production build chain: build_project.py → build_wasm_engine.py → "
        f"stage_mobile_wasm.py → build_static_frontend.py → build_tauri_release.py\n"
        f"  Installer Pipeline V2 is not yet implemented."
    )


def raise_v1_retired(component: str) -> None:
    raise InstallerPipelineV1RetiredError(retire_message(component))


def retire_script(script_name: str) -> None:
    raise_v1_retired(f"scripts/{script_name}")


def make_retired_module_stub(module_name: str) -> str:
    """Generate stub source for a retired release module."""
    return f'''"""Installer Pipeline V1 module — RETIRED (Phase CLEAN-14)."""

from __future__ import annotations


def __getattr__(name: str):
    from buildlib.v1_retired import raise_v1_retired
    raise_v1_retired("{module_name}." + name)


def __dir__():
    return []
'''


def make_retired_script_stub(script_name: str) -> str:
    return f'''#!/usr/bin/env python3
"""Installer Pipeline V1 script — RETIRED (Phase CLEAN-14)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from buildlib.v1_retired import retire_script


def main() -> int:
    retire_script("{script_name}")


if __name__ == "__main__":
    raise SystemExit(main())
'''
