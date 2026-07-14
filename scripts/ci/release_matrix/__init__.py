"""CI release matrix helpers (Phase F-I).

Orchestration metadata only — CI must not become an artifact authority.
Jobs produce platform packages that REL/RC assembly consumes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MatrixJob:
    id: str
    runner: str
    produces: tuple[str, ...]
    notes: str


RELEASE_MATRIX: tuple[MatrixJob, ...] = (
    MatrixJob(
        id="windows",
        runner="windows-latest",
        produces=("windows.desktop_shell", "windows.zip", "windows.installer"),
        notes="Tauri + Authenticode (ORAE_WIN_* secrets)",
    ),
    MatrixJob(
        id="linux",
        runner="ubuntu-latest",
        produces=("linux.desktop_shell", "linux.appimage", "linux.flatpak"),
        notes="Tauri ELF + AppImage/Flatpak + optional GPG (ORAE_LINUX_GPG_*)",
    ),
    MatrixJob(
        id="macos",
        runner="macos-latest",
        produces=("macos.application_bundle", "macos.dmg"),
        notes="Tauri .app + codesign/notarization (ORAE_MACOS_*)",
    ),
    MatrixJob(
        id="android",
        runner="ubuntu-latest",
        produces=("android.application_package", "android.apk", "android.aab"),
        notes="Expo/EAS build → BUILD_GRAPH register → REL package → apksigner",
    ),
    MatrixJob(
        id="ios",
        runner="macos-latest",
        produces=("ios.application_package", "ios.ipa"),
        notes="EAS/Xcode → BUILD_GRAPH register → REL package → codesign",
    ),
)


def matrix_as_dict() -> dict[str, Any]:
    return {
        "schema": "orae.ci_release_matrix/v1",
        "authority": "REL consumes BUILD_GRAPH artifacts; CI is not a science authority",
        "jobs": [
            {
                "id": job.id,
                "runner": job.runner,
                "produces": list(job.produces),
                "notes": job.notes,
            }
            for job in RELEASE_MATRIX
        ],
        "aggregate": [
            "assemble_release_candidate.py --snapshot-id <id> --sign",
            "verify evidence_manifest.json",
            "publish (out of scope for Phase F automation)",
        ],
    }


__all__ = ["MatrixJob", "RELEASE_MATRIX", "matrix_as_dict"]
