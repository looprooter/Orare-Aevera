# Orae Aevara — Project Architecture (Publication Overview)

A human-oriented map of the system, not an implementation manual.

Publisher: **Alien-Archaean Compositor** · Author: **Owen Archaea**

---

## One sentence

Orae Aevara is a **certified scientific runtime** (calendar + cosmology) that inhabits many platforms through thin native shells — with evidence that every package descends from the same certified snapshot.

---

## The five public concepts

### 1. BUILD_GRAPH

The production build authority. It generates:

- Calendar WASM
- COSMOLOGY bundle
- UAEC
- Frontend provenance
- Runtime Bundle
- Platform adapters (desktop shells, mobile packages)

It never issues installers and never holds signing keys.

### 2. Runtime Bundle

The singular production runtime the applications host.  
All platforms bind to **one** Runtime Bundle identity for a given release.

### 3. Platform Artifacts

Native host adapters only:

| Platform | Kind |
|----------|------|
| Windows / Linux | `desktop_shell` |
| macOS | `application_bundle` |
| Android / iOS | `application_package` |

They wrap the certified runtime. They do not fork science.

### 4. Snapshotter

Records digests of already-produced artifacts into an immutable Release Snapshot.  
It invents nothing. It rebuilds nothing.

### 5. REL (Release Engineering)

Consumes the snapshot and wraps platform artifacts into distribution formats:

ZIP / Installer · AppImage / Flatpak · DMG · APK / AAB · IPA

Then assembles a **Release Candidate** with checksums and evidence.  
Signing certifies packages (PUB-2); REL packaging never alters Calendar or COSMOLOGY.

---

## Evidence chain (why trust is possible)

```text
Package  →  digest (± signature)
    →  platform artifact
    →  Release Snapshot
    →  Runtime Bundle · Calendar · COSMOLOGY · UAEC
```

Readers verify this chain with [VERIFYING_ORAE_RELEASES.md](VERIFYING_ORAE_RELEASES.md).

---

## Development vs production

| Mode | Purpose |
|------|---------|
| **Development** | FastAPI + Python reference engine for iteration and parity |
| **Production** | Offline WASM Runtime Bundle; no Python engine required at runtime |

End users run production packages only.

---

## Source availability

The repository is published for **transparency and independent verification**.  
It is **not** an open contribution project. Modification and redistribution remain governed by [LICENSE](../../LICENSE).

---

## Deeper technical docs

Internal engineering documents live under `docs/development/` and `docs/architecture/`.  
This page is the publication-facing summary.
