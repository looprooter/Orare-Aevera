"""
Sidereal reference frame curation — presentation offsets only.

Each tradition's current ayanamsha is derived from the live IAU precession scalar
(precession_since_j2000_deg) plus a fixed J2000.0 convention offset. No new
precession models or engine mathematics.
"""

from __future__ import annotations

from typing import Any

from COSMOLOGY.utils.math import normalize_degrees

# J2000.0 ayanamsha constants (deg) layered on precession_since_j2000_deg.
# Same precession rate as the engine; offsets match widely published tradition values at J2000.
_J2000_AYANAMSHA_OFFSET_DEG: dict[str, float] = {
    "fagan_bradley": 24.0 + 44.0 / 60.0 + 21.0 / 3600.0,
    "lahiri": 23.0 + 51.0 / 60.0 + 22.0 / 3600.0,
    "raman": 22.0 + 30.0 / 60.0 + 25.0 / 3600.0,
    "krishnamurti": 23.0 + 53.0 / 60.0 + 38.0 / 3600.0,
    "yukteswar": 22.0 + 16.0 / 60.0 + 37.0 / 3600.0,
}

_FRAME_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "id": "fagan_bradley",
        "display_name": "Fagan–Bradley",
        "reference_origin": "Vernal Equinox ≈ Aries boundary alignment",
        "reference_star": "Associated with Aldebaran / Antares axis tradition",
        "reference_epoch_ce": 221,
        "reference_epoch_label": "≈ 221 CE",
    },
    {
        "id": "lahiri",
        "display_name": "Lahiri",
        "reference_origin": "Chitra (Spica) alignment",
        "reference_star": "Spica (Chitra)",
        "reference_epoch_ce": 285,
        "reference_epoch_label": "≈ 285 CE",
    },
    {
        "id": "raman",
        "display_name": "Raman",
        "reference_origin": "Traditional sidereal reconstruction",
        "reference_star": "Spica-derived",
        "reference_epoch_ce": 397,
        "reference_epoch_label": "≈ 397 CE",
    },
    {
        "id": "krishnamurti",
        "display_name": "Krishnamurti",
        "reference_origin": "KP refinement of Lahiri",
        "reference_star": "Spica (Chitra)",
        "reference_epoch_ce": 291,
        "reference_epoch_label": "≈ 291 CE",
    },
    {
        "id": "yukteswar",
        "display_name": "Yukteswar",
        "reference_origin": "Alternative precessional interpretation",
        "reference_star": "Not star-anchored",
        "reference_epoch_ce": 499,
        "reference_epoch_label": "≈ 499 CE",
    },
)


def build_sidereal_reference_frames(precession_since_j2000_deg: float | None) -> dict[str, Any]:
    """
    Build sidereal reference frame comparison block for Observatory curation.

    current_ayanamsha_deg = normalize(precession_since_j2000_deg + tradition_j2000_offset)
    """
    base = float(precession_since_j2000_deg or 0.0)
    frames: dict[str, Any] = {}
    for spec in _FRAME_CATALOG:
        frame_id = spec["id"]
        offset = _J2000_AYANAMSHA_OFFSET_DEG[frame_id]
        frames[frame_id] = {
            "reference_origin": spec["reference_origin"],
            "reference_star": spec["reference_star"],
            "reference_epoch_label": spec["reference_epoch_label"],
            "current_ayanamsha_deg": normalize_degrees(base + offset),
        }
    return frames
