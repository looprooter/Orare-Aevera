#!/usr/bin/env python3
"""Retired root wrapper — use scripts/build/build_project.py (REL-0B)."""

from __future__ import annotations

import sys


def main() -> int:
    sys.stderr.write(
        "scripts/build_release_all.py is retired (REL-0B).\n"
        "\n"
        "Use:\n"
        "  poetry run python scripts/build/build_project.py\n"
        "\n"
        "Authority: docs/development/BUILD_GRAPH.md\n"
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
