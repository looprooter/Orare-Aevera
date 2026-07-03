"""Installer Pipeline V1 module — RETIRED (Phase CLEAN-14)."""

from __future__ import annotations


def __getattr__(name: str):
    from release.v1_retired import raise_v1_retired
    raise_v1_retired("release.frontend_bundle_hygiene." + name)


def __dir__():
    return []
