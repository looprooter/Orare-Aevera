"""Canonical paths for Cosmology_v1 datasets (Phase 8)."""

from __future__ import annotations

from pathlib import Path

# Repository root (Oracle_LLM folder on disk — Aevara product root)
REPO_ROOT = Path(__file__).resolve().parent.parent
LEGACY_ROOT = REPO_ROOT / "legacy"


class RepoDataPaths:
    """All non-code artifacts live under DATA/."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or REPO_ROOT) / "DATA"

    @property
    def reference(self) -> Path:
        return self.root / "reference"

    @property
    def horizons(self) -> Path:
        return self.root / "horizons"

    @property
    def horizons_drift_validation(self) -> Path:
        return self.horizons / "drift_validation"

    @property
    def horizons_barycentric(self) -> Path:
        return self.horizons / "barycentric"

    @property
    def horizons_vectors(self) -> Path:
        return self.horizons / "vectors"

    @property
    def validation(self) -> Path:
        return self.root / "validation"

    @property
    def validation_history(self) -> Path:
        return self.validation / "history"

    @property
    def audits(self) -> Path:
        """Generated audit JSON (Phase 18B — archived under legacy/data/audits)."""
        return LEGACY_ROOT / "data" / "audits"

    @property
    def legacy_horizons(self) -> Path:
        """Archived Horizons oracle-epoch reference snapshots."""
        return LEGACY_ROOT / "data" / "horizons"

    def drift_validation_file(self, name: str) -> Path:
        """Resolve drift-validation Horizons JSON (DATA first, then legacy archive)."""
        for base in (self.horizons_drift_validation, self.legacy_horizons / "drift_validation"):
            path = base / name
            if path.is_file():
                return path
        return self.horizons_drift_validation / name

    def drift_validation_vector_file(self, name: str) -> Path:
        """Resolve drift-validation vector JSON (DATA first, then legacy archive)."""
        for base in (
            self.horizons_drift_validation / "vectors",
            self.legacy_horizons / "drift_validation" / "vectors",
        ):
            path = base / name
            if path.is_file():
                return path
        return self.horizons_drift_validation / "vectors" / name

    @property
    def stability(self) -> Path:
        return self.root / "stability"

    def resolve(self, *parts: str) -> Path:
        return self.root.joinpath(*parts)

    def find_json(self, filename: str) -> Path | None:
        """Locate a JSON artifact (horizons, validation, or legacy COSMOLOGY path)."""
        candidates = [
            self.validation / filename,
            self.horizons / filename,
            self.horizons_vectors / filename,
            self.horizons_drift_validation / filename,
            self.horizons_drift_validation / "vectors" / filename,
            self.reference / filename,
            self.audits / filename,
            self.legacy_horizons / filename,
            self.legacy_horizons / "drift_validation" / filename,
            self.legacy_horizons / "vectors" / filename,
            self.legacy_horizons / "drift_validation" / "vectors" / filename,
            # Legacy locations (backward compatibility)
            REPO_ROOT / "COSMOLOGY" / "observatory" / "external_data" / filename,
            REPO_ROOT / "COSMOLOGY" / "reference" / filename,
        ]
        for p in candidates:
            if p.is_file():
                return p
        return None

    def manifest_relative(self, path: Path) -> str:
        """Stable repo-relative path string for validation_manifest entries."""
        try:
            rel = path.relative_to(REPO_ROOT)
        except ValueError:
            return str(path)
        return rel.as_posix()


paths = RepoDataPaths()

# Legacy COSMOLOGY paths (read-only fallback during migration)
LEGACY_OBSERVATORY_EXTERNAL = REPO_ROOT / "COSMOLOGY" / "observatory" / "external_data"
LEGACY_COSMOLOGY_REFERENCE = REPO_ROOT / "COSMOLOGY" / "reference"
LEGACY_COSMOLOGY_ACCURACY = REPO_ROOT / "COSMOLOGY" / "accuracy"
LEGACY_COSMOLOGY_STABILITY = REPO_ROOT / "COSMOLOGY" / "stability"
