"""Evidence / package SHA-256 hashing (REL-2A).

Artifact digests remain owned by BUILD_GRAPH witnesses and snapshot pins.
This module hashes package and evidence file bytes only.
"""

from __future__ import annotations

import hashlib
from pathlib import Path


def sha256_file(path: Path | str) -> str:
    """Return lowercase hex SHA-256 of file bytes. Deterministic."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Cannot hash missing file: {file_path}")
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
