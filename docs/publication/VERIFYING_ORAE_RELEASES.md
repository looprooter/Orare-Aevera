# Verifying Orae Aevara Releases

**Do not trust this release. Verify it.**

Orae Aevara publishes source-available builds with an evidence chain you can check independently. This guide is for Version **1.0.1** and later.

Publisher: **Alien-Archaean Compositor**  
Author: **Owen Archaea**

---

## What you are verifying

A complete release descends from one certified Release Snapshot:

```text
Package bytes
    ↓
SHA-256 (and later GPG / platform signatures)
    ↓
Platform package manifest
    ↓
Platform artifact (shell / APK / IPA / …)
    ↓
Release Snapshot
    ↓
Runtime Bundle · Calendar · COSMOLOGY · UAEC
```

BUILD_GRAPH produces certified artifacts. REL packages them. Signing (PUB-2) certifies packages. Neither layer reinvent science.

---

## 1. SHA-256 verification (required for every release)

Each Release Candidate includes:

```text
checksums/SHA256SUMS
```

On Unix-like systems:

```bash
cd OraeAevara-1.0.1
sha256sum -c checksums/SHA256SUMS
```

On Windows (PowerShell):

```powershell
Get-Content checksums\SHA256SUMS | ForEach-Object {
  $hash, $path = $_ -split '\s+', 2
  $actual = (Get-FileHash $path.Trim() -Algorithm SHA256).Hash.ToLower()
  if ($actual -ne $hash.ToLower()) { throw "FAIL $path" } else { "OK $path" }
}
```

**Expect:** every listed package matches.  
**Fail closed:** any mismatch means the package is not the certified build.

---

## 2. GPG verification (PUB-2 and later)

Unsigned rehearsals (PUB-1) ship checksums without signatures.

Official published releases (PUB-2+) include:

```text
checksums/SHA256SUMS
signatures/SHA256SUMS.asc   # or checksums/SHA256SUMS.asc
```

Import the publisher’s public key (published with the GitHub Release / project key page), then:

```bash
gpg --verify signatures/SHA256SUMS.asc checksums/SHA256SUMS
sha256sum -c checksums/SHA256SUMS
```

Platform-native signatures (Authenticode, Apple notarization, Android/iOS signing) are recorded in `evidence/evidence_manifest.json` when present.

---

## 3. Release Candidate identity

Open `release_candidate.json`. Confirm:

| Field | Must show |
|-------|-----------|
| `release_candidate` | `OraeAevara-1.0.1` (or the version you downloaded) |
| `snapshot_id` | A fixed hex id for that build |
| `science.runtime_bundle_sha256` | Non-empty digest |
| `science.calendar_sha256` | Non-empty (when bound) |
| `science.cosmology_sha256` | Non-empty (when bound) |
| `science.uaec_sha256` | Non-empty (when bound) |
| `platforms.*.package_sha256` | Matches `SHA256SUMS` |

Also read `release_notes.md` and `evidence/evidence_manifest.json`.

---

## 4. Runtime Bundle identity

The Runtime Bundle is the singular production runtime authority.

1. Locate `science.runtime_bundle_sha256` in the Release Candidate.
2. If you have the source tree for that release, compare to the Runtime Bundle manifest digest used when the snapshot was taken.
3. Packages that claim a different Runtime Bundle digest are **not** the same scientific release.

---

## 5. Snapshot binding

Each platform package has a package manifesto under `dist/release/platforms/<platform>/` (or staged evidence) with:

`derived_from_snapshot_id`

That id **must** equal `snapshot_id` in the Release Candidate. Wrong snapshot → reject.

---

## 6. Authorities (who is allowed to do what)

| Layer | May do | Must not do |
|-------|--------|-------------|
| **BUILD_GRAPH** | Produce certified science + platform adapters | Package installers; hold signing keys |
| **Snapshotter** | Record digests of existing artifacts | Invent artifacts or rebuild science |
| **REL** | Package adapters into distribution formats; sign | Call BUILD_GRAPH; alter science |
| **Signing** | Certify package authenticity | Change bytes of Calendar / COSMOLOGY / Runtime |

---

## 7. Scientific certification

A verified release demonstrates:

1. Package hashes match the candidate.
2. Packages bind one snapshot.
3. That snapshot binds one Runtime Bundle, Calendar, COSMOLOGY, and UAEC.
4. (PUB-2+) Signatures authenticate the publisher identity.

If any of these fail, treat the artifact as **untrusted**.

---

## Further reading

- [RELEASE_PROCESS.md](RELEASE_PROCESS.md)
- [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md)
- [PHASE_F_RELEASE_CERTIFICATION.md](../development/PHASE_F_RELEASE_CERTIFICATION.md)
