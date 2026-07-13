#!/usr/bin/env python3
"""Retired alias — use scripts/build/build_project.py (REL-0B)."""

from __future__ import annotations

import sys


def main() -> int:
    sys.stderr.write(
        "build_release_all.py is retired (REL-0B).\n"
        "\n"
        "Use the authoritative production entry point:\n"
        "  poetry run python scripts/build/build_project.py\n"
        "\n"
        "Authority: docs/development/BUILD_GRAPH.md\n"
        "Historical alias: _archive/installer_pipeline_v1/orphaned_live_scripts/\n"
        "Installer Pipeline V2 has not begun.\n"
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
