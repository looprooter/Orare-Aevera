"""Phase F-A — Release Candidate assembly (REL).

Binds snapshot science digests to packaged outputs.
Never rebuilds science. Never invokes BUILD_GRAPH.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from releng.common.hashing import sha256_file
from releng.common.identity import AUTHOR, PUBLISHER
from releng.common.paths import (
    KNOWN_PLATFORMS,
    platform_manifest_path,
    release_candidate_dir,
    release_evidence_path,
    resolve_repo_path,
    to_repo_relative,
)
from releng.common.release_scope import (
    ReleaseScope,
    filter_platforms,
    parse_release_scope,
)
from releng.common.snapshot import SnapshotView, load_snapshot
from releng.common.validation import PackagingGateError

RELEASE_CANDIDATE_SCHEMA = "orae.release_candidate/v1"
EVIDENCE_MANIFEST_SCHEMA = "orae.release_evidence/v1"


class ReleaseCandidateError(PackagingGateError):
    """Fail-closed release candidate assembly error."""


@dataclass(frozen=True)
class PlatformPackageEntry:
    platform: str
    package_path: str
    package_sha256: str
    package_manifest_path: str | None
    signed: bool = False
    signature_method: str | None = None
    signature_path: str | None = None
    signature_evidence: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "platform": self.platform,
            "package_path": self.package_path,
            "package_sha256": self.package_sha256,
            "package_manifest_path": self.package_manifest_path,
            "signed": self.signed,
            "signature_method": self.signature_method,
            "signature_path": self.signature_path,
            "signature_evidence": dict(self.signature_evidence),
        }


@dataclass(frozen=True)
class ReleaseCandidate:
    release_id: str
    snapshot_id: str
    product_name: str
    product_version: str
    runtime_bundle_sha256: str | None
    calendar_sha256: str | None
    cosmology_sha256: str | None
    uaec_sha256: str | None
    platforms: Mapping[str, PlatformPackageEntry]
    created_at_utc: str
    manifest_path: Path
    evidence_path: Path | None = None
    release_scope: ReleaseScope | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema": RELEASE_CANDIDATE_SCHEMA,
            "release_candidate": self.release_id,
            "snapshot_id": self.snapshot_id,
            "product": {
                "name": self.product_name,
                "version": self.product_version,
            },
            "publisher": PUBLISHER,
            "author": AUTHOR,
            "science": {
                "runtime_bundle_sha256": self.runtime_bundle_sha256,
                "calendar_sha256": self.calendar_sha256,
                "cosmology_sha256": self.cosmology_sha256,
                "uaec_sha256": self.uaec_sha256,
            },
            "platforms": {
                name: entry.to_dict() for name, entry in sorted(self.platforms.items())
            },
            "created_at_utc": self.created_at_utc,
        }
        if self.release_scope is not None:
            payload["release_scope"] = self.release_scope.to_evidence()
        return payload


def _artifact_digest(snapshot: SnapshotView, role: str) -> str | None:
    ref = snapshot.artifacts.get(role)
    if ref is None:
        return None
    if ref.sha256:
        return ref.sha256.lower()
    if ref.manifest_sha256:
        return ref.manifest_sha256.lower()
    return None


def science_digests_from_snapshot(snapshot: SnapshotView) -> dict[str, str | None]:
    """Extract singular science digests from snapshot (binding only)."""
    runtime = _artifact_digest(snapshot, "runtime_bundle")
    # Also accept witness runtime_bundle_manifest
    if runtime is None:
        wit = snapshot.witnesses.get("runtime_bundle_manifest")
        if wit and wit.sha256:
            runtime = wit.sha256.lower()
    calendar = _artifact_digest(snapshot, "calendar_wasm")
    cosmology = _artifact_digest(snapshot, "cosmology_bundle")
    uaec = _artifact_digest(snapshot, "uaec")
    if uaec is None:
        uaec_wit = snapshot.witnesses.get("uaec_manifest")
        if uaec_wit and uaec_wit.sha256:
            uaec = uaec_wit.sha256.lower()
    return {
        "runtime_bundle_sha256": runtime,
        "calendar_sha256": calendar,
        "cosmology_sha256": cosmology,
        "uaec_sha256": uaec,
    }


def collect_platform_packages(
    snapshot: SnapshotView,
    *,
    platforms: set[str] | None = None,
    package_overrides: Mapping[str, Path] | None = None,
    manifest_overrides: Mapping[str, Path] | None = None,
) -> dict[str, PlatformPackageEntry]:
    """
    Collect REL package manifests bound to this snapshot.

    Fail closed if a platform manifest claims a different snapshot_id.
    """
    wanted = platforms if platforms is not None else set(KNOWN_PLATFORMS)
    found: dict[str, PlatformPackageEntry] = {}
    overrides = dict(package_overrides or {})
    man_overrides = dict(manifest_overrides or {})

    for platform in sorted(wanted):
        if platform not in KNOWN_PLATFORMS:
            raise ReleaseCandidateError(f"Unknown platform: {platform}")

        if platform in overrides:
            pkg = Path(overrides[platform])
            if not pkg.is_file():
                raise ReleaseCandidateError(f"Override package missing: {pkg}")
            found[platform] = PlatformPackageEntry(
                platform=platform,
                package_path=to_repo_relative(pkg),
                package_sha256=sha256_file(pkg),
                package_manifest_path=None,
            )
            continue

        man_path = man_overrides.get(platform) or platform_manifest_path(platform)
        if not man_path.is_file():
            continue
        try:
            raw = json.loads(man_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ReleaseCandidateError(
                f"Invalid package manifest JSON: {man_path}: {exc}"
            ) from exc
        if not isinstance(raw, dict):
            raise ReleaseCandidateError(f"Package manifest root must be object: {man_path}")

        derived = str(raw.get("derived_from_snapshot_id") or "").strip()
        if derived != snapshot.snapshot_id:
            raise ReleaseCandidateError(
                f"Snapshot binding failure for {platform}:\n"
                f"manifest claims snapshot {derived!r}\n"
                f"candidate requires {snapshot.snapshot_id!r}"
            )

        package_rel = str(raw.get("package_path") or "").strip()
        package_sha = str(raw.get("package_sha256") or "").strip().lower()
        if not package_rel or not package_sha:
            raise ReleaseCandidateError(
                f"Package path/sha256 missing in {man_path}"
            )
        pkg = resolve_repo_path(package_rel)
        if not pkg.is_file():
            raise ReleaseCandidateError(
                f"Package listed in manifest missing on disk: {pkg}"
            )
        actual = sha256_file(pkg)
        if actual != package_sha:
            raise ReleaseCandidateError(
                f"Package digest mismatch for {platform}\n"
                f"manifest: {package_sha}\nactual: {actual}"
            )
        found[platform] = PlatformPackageEntry(
            platform=platform,
            package_path=to_repo_relative(pkg),
            package_sha256=package_sha,
            package_manifest_path=to_repo_relative(man_path),
        )
    return found


def write_evidence_manifest(candidate: ReleaseCandidate) -> Path:
    """Write deterministic evidence chain under candidates/<id>/evidence/."""
    out = release_evidence_path(candidate.release_id)
    # When using alternate roots, caller may patch path — write next to candidate.
    if candidate.manifest_path.parent.is_dir():
        out = candidate.manifest_path.parent / "evidence" / "evidence_manifest.json"
    out.parent.mkdir(parents=True, exist_ok=True)

    platforms_block: dict[str, Any] = {}
    for name, entry in sorted(candidate.platforms.items()):
        platforms_block[name] = {
            "package_sha256": entry.package_sha256,
            "package_path": entry.package_path,
            "signed": entry.signed,
            "signature_method": entry.signature_method,
            "signature_path": entry.signature_path,
            "signature_evidence": dict(entry.signature_evidence),
            "chain": [
                "package",
                "signature" if entry.signed else "unsigned",
                "platform_artifact",
                "snapshot",
                "runtime_bundle",
                "cosmology",
                "calendar",
            ],
        }

    payload = {
        "schema": EVIDENCE_MANIFEST_SCHEMA,
        "release": candidate.release_id,
        "snapshot_id": candidate.snapshot_id,
        "publisher": PUBLISHER,
        "author": AUTHOR,
        "science": {
            "runtime_bundle_sha256": candidate.runtime_bundle_sha256,
            "calendar_sha256": candidate.calendar_sha256,
            "cosmology_sha256": candidate.cosmology_sha256,
            "uaec_sha256": candidate.uaec_sha256,
        },
        "platforms": platforms_block,
        "trust_summary": {
            name: ("signed" if entry.signed else "unsigned_development")
            for name, entry in sorted(candidate.platforms.items())
        },
        "created_at_utc": candidate.created_at_utc,
    }
    if candidate.release_scope is not None:
        scope_ev = candidate.release_scope.to_evidence()
        payload["release_scope"] = scope_ev["name"]
        payload["validated_platforms"] = scope_ev["validated_platforms"]
        payload["excluded_platforms"] = scope_ev["excluded_platforms"]
        payload["scoped_packages"] = scope_ev["packages"]
    out.write_text(
        json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8"
    )
    return out


def write_checksums(candidate: ReleaseCandidate, packages_dir: Path) -> Path:
    """Write unsigned SHA-256 checksums for staged packages (PUB-1)."""
    checksums_dir = packages_dir.parent / "checksums"
    checksums_dir.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for name, entry in sorted(candidate.platforms.items()):
        pkg = packages_dir / Path(entry.package_path).name
        if not pkg.is_file():
            pkg = resolve_repo_path(entry.package_path)
        digest = sha256_file(pkg)
        if digest != entry.package_sha256.lower():
            raise ReleaseCandidateError(
                f"Checksum stage digest drift for {name}: {pkg}"
            )
        lines.append(f"{digest}  packages/{pkg.name}")
    out = checksums_dir / "SHA256SUMS"
    out.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    readme = checksums_dir / "README.md"
    readme.write_text(
        (
            "# Checksums (unsigned)\n\n"
            "These SHA-256 digests are generated during Release Candidate assembly.\n"
            "GPG signatures over this file are produced in PUB-2 "
            "(`SHA256SUMS.asc`) and are **not** present in unsigned rehearsal.\n"
        ),
        encoding="utf-8",
    )
    return out


def write_signatures_placeholder(candidate_dir: Path) -> Path:
    """Create signatures/ directory with PUB-2 guidance (empty of production sigs)."""
    sig_dir = candidate_dir / "signatures"
    sig_dir.mkdir(parents=True, exist_ok=True)
    readme = sig_dir / "README.md"
    readme.write_text(
        (
            "# Signatures\n\n"
            "Production cryptographic signatures are produced in **PUB-2**.\n\n"
            "Expected after PUB-2:\n\n"
            "- `SHA256SUMS.asc` — GPG signature over `checksums/SHA256SUMS`\n"
            "- Platform-native signatures (Authenticode, codesign, apksigner, etc.)\n"
            "  as evidence references in `evidence/evidence_manifest.json`\n\n"
            "PUB-1 (this rehearsal) intentionally leaves this directory without "
            "production signatures.\n"
        ),
        encoding="utf-8",
    )
    return sig_dir


def write_release_notes(candidate: ReleaseCandidate, candidate_dir: Path) -> Path:
    """Human-readable release notes beside the candidate (layout polish)."""
    out = candidate_dir / "release_notes.md"
    platforms = "\n".join(
        f"- **{name}**: `{Path(entry.package_path).name}` "
        f"(`{entry.package_sha256[:16]}…`, "
        f"{'signed' if entry.signed else 'unsigned'})"
        for name, entry in sorted(candidate.platforms.items())
    ) or "- _(no platform packages in this candidate)_"
    body = (
        f"# Orae Aevara {candidate.product_version}\n\n"
        f"**Release candidate:** `{candidate.release_id}`  \n"
        f"**Snapshot:** `{candidate.snapshot_id}`  \n"
        f"**Publisher:** {PUBLISHER}  \n"
        f"**Author:** {AUTHOR}  \n"
        f"**Created (UTC):** {candidate.created_at_utc}\n\n"
        "## Science identity\n\n"
        f"- Runtime Bundle: `{candidate.runtime_bundle_sha256}`\n"
        f"- Calendar: `{candidate.calendar_sha256}`\n"
        f"- COSMOLOGY: `{candidate.cosmology_sha256}`\n"
        f"- UAEC: `{candidate.uaec_sha256}`\n\n"
        "## Platform packages\n\n"
        f"{platforms}\n\n"
        "## Verification\n\n"
        "Do not trust this release. Verify it.\n\n"
        "See `docs/publication/VERIFYING_ORAE_RELEASES.md`.\n\n"
        "Signed Release Candidates include Authenticode (Windows installer) "
        "verification evidence under `evidence/` and checksums under `checksums/`.\n"
    )
    out.write_text(body, encoding="utf-8")
    return out


def verify_checksums_file(candidate_dir: Path) -> None:
    """Fail closed if SHA256SUMS does not match staged packages."""
    sums = candidate_dir / "checksums" / "SHA256SUMS"
    if not sums.is_file():
        raise ReleaseCandidateError(f"Missing checksums file: {sums}")
    for line in sums.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2:
            raise ReleaseCandidateError(f"Malformed SHA256SUMS line: {line!r}")
        expected, rel = parts[0].lower(), parts[1]
        path = candidate_dir / rel
        if not path.is_file():
            raise ReleaseCandidateError(f"Checksum lists missing package: {path}")
        actual = sha256_file(path)
        if actual != expected:
            raise ReleaseCandidateError(
                f"Checksum verification failed for {rel}\n"
                f"expected: {expected}\nactual: {actual}"
            )


def assemble_release_candidate(
    snapshot_id: str,
    *,
    release_id: str | None = None,
    snapshot_manifest_path: Path | None = None,
    platforms: set[str] | None = None,
    package_overrides: Mapping[str, Path] | None = None,
    manifest_overrides: Mapping[str, Path] | None = None,
    require_platforms: set[str] | None = None,
    staging_root: Path | None = None,
    created_at_utc: str | None = None,
    sign: bool = False,
    require_signed: bool = False,
    release_scope: str | ReleaseScope | None = None,
) -> ReleaseCandidate:
    """
    Assemble a Release Candidate from snapshot + REL packages.

    When staging_root is set (tests), write under that tree instead of live dist/.
    Layout (PUB-1 polish):
      packages/ checksums/ signatures/ evidence/
      release_candidate.json release_notes.md

    ``release_scope`` narrows snapshot Artifact Gate + which platforms may assemble.
    """
    scope = parse_release_scope(release_scope)
    snapshot = load_snapshot(
        snapshot_id,
        require_certified=True,
        manifest_path=snapshot_manifest_path,
        release_scope=scope,
    )
    science = science_digests_from_snapshot(snapshot)
    if not science["runtime_bundle_sha256"]:
        raise ReleaseCandidateError(
            "Release Candidate requires runtime_bundle digest in snapshot"
        )

    wanted = platforms if platforms is not None else set(KNOWN_PLATFORMS)
    wanted = filter_platforms(wanted, scope)
    if require_platforms:
        require_filtered = filter_platforms(set(require_platforms), scope)
    else:
        require_filtered = None

    packages = collect_platform_packages(
        snapshot,
        platforms=wanted,
        package_overrides=package_overrides,
        manifest_overrides=manifest_overrides,
    )
    if require_filtered:
        missing = sorted(set(require_filtered) - set(packages))
        if missing:
            raise ReleaseCandidateError(
                f"Required platforms missing from candidate: {missing}"
            )

    rid = release_id or f"OraeAevara-{snapshot.product_version}"
    timestamp = created_at_utc or datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )

    if staging_root is not None:
        cand_dir = Path(staging_root) / rid
    else:
        cand_dir = release_candidate_dir(rid)
    cand_dir.mkdir(parents=True, exist_ok=True)
    packages_out = cand_dir / "packages"
    packages_out.mkdir(parents=True, exist_ok=True)

    # Stage copies of packages into candidate tree (byte-preserving).
    staged_entries: dict[str, PlatformPackageEntry] = {}
    for platform, entry in packages.items():
        src = resolve_repo_path(entry.package_path)
        dest = packages_out / src.name
        if src.resolve() != dest.resolve():
            shutil.copy2(src, dest)
        if sha256_file(dest) != entry.package_sha256:
            raise ReleaseCandidateError(
                f"Staged package digest drift for {platform}: {dest}"
            )

        signed = False
        sig_method = None
        sig_path = None
        sig_evidence: dict[str, Any] = {}
        if sign:
            from releng.signing import sign_package

            result = sign_package(
                platform,
                dest,
                product_version=snapshot.product_version,
                snapshot_id=snapshot.snapshot_id,
                require_signed=require_signed,
            )
            signed = result.signed
            sig_method = result.method
            sig_path = (
                to_repo_relative(result.signature_path)
                if result.signature_path
                else None
            )
            sig_evidence = dict(result.evidence)
            if require_signed and not signed:
                # ZIP/portables are checksum-only on Windows — not an Authenticode miss.
                if result.method != "authenticode_skipped_non_pe":
                    raise ReleaseCandidateError(
                        f"Signing required for {platform} but result was unsigned"
                    )
            # Authenticode mutates the PE — re-bind digest after sign.
            package_digest = sha256_file(dest)
            if signed and src.resolve() != dest.resolve():
                shutil.copy2(dest, src)
        else:
            package_digest = entry.package_sha256

        staged_entries[platform] = PlatformPackageEntry(
            platform=platform,
            package_path=to_repo_relative(dest),
            package_sha256=package_digest,
            package_manifest_path=entry.package_manifest_path,
            signed=signed,
            signature_method=sig_method,
            signature_path=sig_path,
            signature_evidence=sig_evidence,
        )

    man_path = cand_dir / "release_candidate.json"
    candidate = ReleaseCandidate(
        release_id=rid,
        snapshot_id=snapshot.snapshot_id,
        product_name=snapshot.product_name,
        product_version=snapshot.product_version,
        runtime_bundle_sha256=science["runtime_bundle_sha256"],
        calendar_sha256=science["calendar_sha256"],
        cosmology_sha256=science["cosmology_sha256"],
        uaec_sha256=science["uaec_sha256"],
        platforms=staged_entries,
        created_at_utc=timestamp,
        manifest_path=man_path,
        release_scope=scope,
    )
    man_path.write_text(
        json.dumps(candidate.to_dict(), indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    evidence_path = write_evidence_manifest(candidate)
    write_checksums(candidate, packages_out)
    write_signatures_placeholder(cand_dir)
    write_release_notes(candidate, cand_dir)
    verify_checksums_file(cand_dir)
    return ReleaseCandidate(
        release_id=candidate.release_id,
        snapshot_id=candidate.snapshot_id,
        product_name=candidate.product_name,
        product_version=candidate.product_version,
        runtime_bundle_sha256=candidate.runtime_bundle_sha256,
        calendar_sha256=candidate.calendar_sha256,
        cosmology_sha256=candidate.cosmology_sha256,
        uaec_sha256=candidate.uaec_sha256,
        platforms=candidate.platforms,
        created_at_utc=candidate.created_at_utc,
        manifest_path=man_path,
        evidence_path=evidence_path,
        release_scope=scope,
    )


def load_release_candidate(path: Path) -> dict[str, Any]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ReleaseCandidateError(f"RC root must be object: {path}")
    if raw.get("schema") != RELEASE_CANDIDATE_SCHEMA:
        raise ReleaseCandidateError(
            f"Invalid RC schema {raw.get('schema')!r}; expected {RELEASE_CANDIDATE_SCHEMA}"
        )
    return raw


def verify_release_candidate_binding(
    candidate: Mapping[str, Any],
    *,
    expected_runtime_sha256: str | None = None,
) -> None:
    """Fail closed if science digests are missing or runtime mismatches."""
    science = candidate.get("science")
    if not isinstance(science, dict):
        raise ReleaseCandidateError("RC missing science block")
    runtime = str(science.get("runtime_bundle_sha256") or "").strip().lower()
    if not runtime:
        raise ReleaseCandidateError("RC missing runtime_bundle_sha256")
    if expected_runtime_sha256 and runtime != expected_runtime_sha256.lower():
        raise ReleaseCandidateError(
            "Runtime Bundle binding mismatch in Release Candidate\n"
            f"expected: {expected_runtime_sha256}\n"
            f"candidate: {runtime}"
        )
    platforms = candidate.get("platforms")
    if not isinstance(platforms, dict) or not platforms:
        raise ReleaseCandidateError("RC has no platforms")


__all__ = [
    "EVIDENCE_MANIFEST_SCHEMA",
    "PlatformPackageEntry",
    "RELEASE_CANDIDATE_SCHEMA",
    "ReleaseCandidate",
    "ReleaseCandidateError",
    "assemble_release_candidate",
    "collect_platform_packages",
    "load_release_candidate",
    "science_digests_from_snapshot",
    "verify_checksums_file",
    "verify_release_candidate_binding",
    "write_checksums",
    "write_evidence_manifest",
    "write_release_notes",
    "write_signatures_placeholder",
]
