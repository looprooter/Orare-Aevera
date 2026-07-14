"""Phase F Release Candidate plane (REL)."""

from __future__ import annotations

from releng.release_candidate.assemble import (
    EVIDENCE_MANIFEST_SCHEMA,
    PlatformPackageEntry,
    RELEASE_CANDIDATE_SCHEMA,
    ReleaseCandidate,
    ReleaseCandidateError,
    assemble_release_candidate,
    collect_platform_packages,
    load_release_candidate,
    science_digests_from_snapshot,
    verify_checksums_file,
    verify_release_candidate_binding,
    write_checksums,
    write_evidence_manifest,
    write_release_notes,
    write_signatures_placeholder,
)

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
