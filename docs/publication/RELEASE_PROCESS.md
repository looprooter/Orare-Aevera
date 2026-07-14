# Orae Aevara Release Process

Publisher: **Alien-Archaean Compositor** · Author: **Owen Archaea**  
Product version documented here: **1.0.1**

---

## Pipeline

```text
BUILD_GRAPH
    produces certified science + platform adapters
        ↓
Release Snapshot
    records digests (immutable binding)
        ↓
REL Packaging
    wraps adapters into distributable packages
        ↓
Release Candidate
    packages/ · checksums/ · evidence/ · release_notes.md
        ↓
Checksums (PUB-1+)
        ↓
Signatures (PUB-2+)
        ↓
GitHub Release (publication)
```

---

## Ownership boundaries

| Stage | Owner | Output |
|-------|-------|--------|
| Science + adapters | BUILD_GRAPH | `dist/artifacts/`, `dist/runtime_bundle/` |
| Binding | Snapshotter | `dist/release/snapshots/<id>/` |
| Distribution packages | REL | `dist/packages/<platform>/` |
| Candidate assembly | REL | `dist/release/candidates/OraeAevara-<version>/` |
| Cryptographic identity | REL signing + publisher keys | signatures / store-native trust |
| Public distribution | Maintainers | GitHub Releases |

**Forbidden inversions**

- BUILD_GRAPH calling REL
- REL calling BUILD_GRAPH
- Signing keys living inside BUILD_GRAPH
- Alternate Runtime Bundles or science forks per platform

---

## Version 1.0.1 tracks

### PUB-1 — Unsigned rehearsal (this phase)

Produces a complete local Release Candidate with checksums and evidence.  
Does **not** upload keys, create signed tags, or publish GitHub Releases.

### PUB-2 — Official cryptographic identity

Adds GPG (and platform-native signing), verifies independently, then publishes Version 1.0.1.

---

## Maintainer commands (summary)

```bash
# 1) Produce certified artifacts (science + host adapters)
poetry run python scripts/build/build_project.py

# 2) Snapshot
poetry run python -m releng.snapshot

# 3) Package platforms (examples)
poetry run python scripts/build/build_windows_release.py --snapshot-id <id>
poetry run python scripts/build/build_linux_release.py --snapshot-id <id>
poetry run python scripts/build/build_macos_release.py --snapshot-id <id>
poetry run python scripts/build/package_android_release.py --snapshot-id <id>
poetry run python scripts/build/package_ios_release.py --snapshot-id <id>

# 4) Assemble candidate (unsigned by default)
poetry run python scripts/build/assemble_release_candidate.py --snapshot-id <id>

# Or run the local unsigned rehearsal helper:
poetry run python scripts/build/rehearse_unsigned_release.py
```

---

## Release Candidate layout

```text
dist/release/candidates/OraeAevara-1.0.1/
  release_candidate.json
  release_notes.md
  packages/
  checksums/
    SHA256SUMS
    README.md
  signatures/
    README.md          # production sigs arrive in PUB-2
  evidence/
    evidence_manifest.json
```

---

## See also

- [VERIFYING_ORAE_RELEASES.md](VERIFYING_ORAE_RELEASES.md)
- [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md)
