"""Phase 20.7 — release bundle smoke tests."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE_DIR = ROOT / "dist" / "OraeAevara_v1.0.1"


def test_release_bundle_artifacts_exist():
    assert (RELEASE_DIR / "OraeAevara_Portable.zip").is_file()
    assert (RELEASE_DIR / "RELEASE_NOTES.md").is_file()
    assert (RELEASE_DIR / "LICENSE.txt").is_file()
    assert (RELEASE_DIR / "SHA256SUMS.txt").is_file()
    sums = (RELEASE_DIR / "SHA256SUMS.txt").read_text(encoding="utf-8")
    assert "OraeAevara_Portable.zip" in sums
