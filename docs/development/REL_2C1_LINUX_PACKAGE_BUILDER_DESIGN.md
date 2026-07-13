# REL-2C.1 — Linux Package Builder Design

| Field | Value |
|-------|-------|
| **Program** | REL-2 — Platform Builders |
| **Phase** | REL-2C.1 — Linux Package Builder Design |
| **Status** | Complete (architecture only) |
| **Authority** | REL-0A … REL-2B constitutions (frozen release law) |
| **Prerequisites** | REL-1A–1E · REL-2A · REL-2A.5 · REL-2B.1 · REL-2B.2 |
| **Date** | 2026-07-12 |
| **Constraint** | Design constitution only — no builders, AppImage creation, Flatpak, signing, CI, or BUILD_GRAPH changes |

---

## 0. Inherited law

```text
BUILD_GRAPH produces certified artifacts.
Release Engineering consumes certified artifacts.
Platform builders wrap artifacts.
Platform builders never rebuild science.
```

### Authority chain (Linux joins as another consumer)

```text
BUILD_GRAPH / build_project.py
        │
        ▼
Certified Artifact Layer
  dist/artifacts/
  dist/runtime_bundle/
  witnesses
  runtime certification
        │
        ▼
Release Snapshot
  dist/release/snapshots/<snapshot_id>/
        │
        ▼
Shared releng foundation (REL-2A)
  paths · snapshot · hashing · manifests · validation · lifecycle
        │
        ▼
Linux Package Builder (REL-2C)
        │
        ▼
Linux package  +  package_manifest.json
```

Linux packaging consumes Release Snapshots **exactly like Windows**.

It does not invent a second production graph, a second snapshotter, or a second evidence schema.

### Forbidden pattern

```text
build_linux_release.py
        │
        ▼
build_project.py   ← FORBIDDEN
        │
        ▼
science
```

### Required pattern

```text
build_project.py → Snapshotter → load_snapshot → Linux wrap → package
```

---

## 1. Linux packaging philosophy

### Responsible for

| Duty | Meaning |
|------|---------|
| **Consume** | Valid `orae.release_snapshot/v1` via `releng.common.snapshot` |
| **Wrap** | Stage snapshot-referenced artifacts into a disposable Linux app tree |
| **Emit package** | One primary Linux distribution file under `dist/packages/linux/` |
| **Emit evidence** | `orae.platform_package_manifest/v1` under `dist/release/platforms/linux/` |
| **Fail closed** | Abort on missing snapshot, digest mismatch, or packaging failure |

### Not responsible for

| Non-duty | Owner |
|----------|-------|
| Building Runtime / Runtime Bundle | BUILD_GRAPH |
| Building Calendar WASM | BUILD_GRAPH |
| Building COSMOLOGY | BUILD_GRAPH |
| Regenerating witnesses (FPR, TER, `release.lock`, …) | BUILD_GRAPH |
| Creating Release Snapshots | REL-2A.5 Snapshotter |
| Signing / notarization | REL-1E (later) |
| Flatpak remotes / store publish | REL-2C.4+ / REL-4 |
| Invoking `build_project.py` | Never |

### Core statement

```text
The Linux builder wraps a frozen Orae state.
It does not create Orae.
```

If Linux work pressures changes into `scripts/releng/common/`, that is a signal REL-2A was incomplete — not a license to redesign the foundation mid-platform.

---

## 2. Packaging format decision

### Evaluation

| Format | Advantages | Disadvantages | Architecture impact |
|--------|------------|---------------|---------------------|
| **AppImage** | Single file; distro-independent; no root; GitHub Releases–friendly; close parity with Windows portable ZIP; snapshot consumer only | Desktop integration weaker than Flatpak; some hosts need `libfuse` / extract-and-run | **Minimal** — wrap staged tree → one artifact |
| **Flatpak** | Software centers; sandboxing; remotes | Runtime/SDK complexity; parallel metadata; heavier CI | Medium — still can wrap same staging later |
| **deb** | Native Debian/Ubuntu | Distro-specific; apt ecosystem; packaging policy surface | High — deployment mechanism, not architecture |
| **rpm** | Native Fedora/RHEL | Distro-specific; rpmbuild ecosystem | High — same |

### Decision

| Role | Format |
|------|--------|
| **Primary (REL-2C.2)** | **AppImage** |
| **Deferred (REL-2C.4)** | Flatpak |
| **Future / out of REL-2C core** | deb, rpm |

### Why AppImage matches Orae’s snapshot architecture

1. **One-to-one analogue of Windows portable ZIP** — single user-facing file from one staged tree.  
2. **Snapshot consumer only** — no package manager, no rebuild of science.  
3. **Boring** — one package, one manifest, one rehearsal (mirrors REL-2B.1 discipline before installer).  
4. **Distribution-plane ready** — GitHub Releases can host AppImages without inventing repo metadata.  
5. **Installer-agnostic staging** — Flatpak later wraps the **same** staged snapshot tree (Windows installer pattern).

deb/rpm are **deployment** mechanisms. They must not redefine artifact authority.

---

## 3. Directory layout

### Frozen outputs

```text
dist/
├── packages/
│   └── linux/
│       └── OraeAevara-<version>-x86_64.AppImage
│
└── release/
    └── platforms/
        └── linux/
            └── package_manifest.json
```

### Naming

| Item | Convention |
|------|------------|
| Package file | `OraeAevara-<product_version>-x86_64.AppImage` |
| Version source | Snapshot `product.version` (never hardcoded) |
| Arch token | `x86_64` for the initial REL-2C target |

### Rejected roots

| Path | Status |
|------|--------|
| `dist/installer/` | Forbidden |
| `out/` / `build/` as package authority | Forbidden |
| `dist/packages/portable/` historical slot | Not live Linux target |
| Per-distro trees under `packaging/linux/` as science sources | Forbidden (templates only if needed later) |

No alternate output roots.

---

## 4. Shared foundation usage

### Reused unchanged (REL-2A)

| Module | Use |
|--------|------|
| `releng.common.paths` | `packages_dir("linux")`, `platform_manifest_path("linux")`, snapshot paths |
| `releng.common.snapshot` | `load_snapshot` / SnapshotView only |
| `releng.common.hashing` | Package SHA-256 |
| `releng.common.manifests` | `write_platform_package_manifest` |
| `releng.common.validation` | Packaging Gate pre/post |
| `releng.common.lifecycle` | `run_packaging(...)` orchestration |

### Linux-only additions (REL-2C.2)

```text
scripts/
├── build/
│   └── build_linux_release.py     # thin CLI
│
└── releng/
    └── linux/
        ├── __init__.py
        └── appimage.py            # AppImage wrap only
```

### Explicit non-change

```text
Linux introduces no changes to scripts/releng/common/.
```

Staging may **reuse** `releng.windows.portable.stage_portable_tree` if the staged tree is platform-neutral, **or** factor a shared `releng.common.staging` / `releng.staging` helper in a later micro-phase **only if** Windows and Linux share identical layout without Windows-named modules. Prefer reuse without renaming churn in REL-2C.2; do not fork staging logic.

If a shared staging extract is needed, it must be a **move of existing wrap logic**, not new science authority.

---

## 5. Builder lifecycle

```text
load snapshot
        │
        ▼
validate snapshot          ← releng.common
        │
        ▼
stage portable tree        ← wrap snapshot refs (shared / Linux-local thin adapter)
        │
        ▼
AppImage creation          ← LINUX-SPECIFIC ONLY
        │
        ▼
hash package               ← releng.common.hashing
        │
        ▼
emit package manifest      ← releng.common.manifests
        │
        ▼
Packaging Gate postflight  ← releng.common.validation
        │
        ▼
SUCCESS (or FAIL CLOSED)
```

### Platform-specific step

Only **AppImage creation** is Linux-specific (tooling: e.g. `appimagetool` / equivalent — selected at REL-2C.2 implementation time without changing this lifecycle).

### CLI (future)

```text
poetry run python scripts/build/build_linux_release.py --snapshot-id <id>
```

Optional: `--snapshot-path`, `--force`, `--allow-uncertified` (same semantics as Windows).

---

## 6. Package contents

The Linux package stages the **same snapshot-referenced assets** validated under Windows REL-2B:

| Content | Source |
|---------|--------|
| Application executable / shell | Snapshot `desktop_shell` (when present) or Linux-appropriate shell artifact when BUILD_GRAPH produces one |
| Runtime Bundle | Snapshot `runtime_bundle` |
| Calendar WASM | Snapshot `calendar_wasm` |
| COSMOLOGY bundle | Snapshot `cosmology_bundle` |
| UAEC | Snapshot `uaec` |
| Frontend assets | Snapshot `frontend` / provenance-backed tree |
| `release.lock.json` | Witness when present |
| `SNAPSHOT.txt` | Packaging metadata (snapshot id + product version) |

### Host reality note

Today’s primary desktop shell artifact is the Windows Tauri exe. REL-2C.2 must **fail closed** if the snapshot lacks a Linux-runnable shell **or** document an explicit engineering track that packages runtime+science assets without claiming a native Linux GUI binary until BUILD_GRAPH emits one.

Architecture rule remains:

```text
Wrap what the snapshot declares.
Never manufacture missing science or pretend a Windows exe is a Linux binary.
```

### Platform Capability Gate

Builders must distinguish two independent failure modes:

```text
Snapshot invalid
        ↓
FAIL  (Packaging Gate / Snapshot Reader)
```

versus

```text
Snapshot valid
        ↓
Platform artifact absent / not Linux-runnable
        ↓
NOT BUILDABLE ON THIS PLATFORM  (Platform Capability Gate)
```

Example: a snapshot with Runtime, Calendar, COSMOLOGY, UAEC, and Frontend, but only a Windows `desktop_shell`, is **not** an invalid snapshot. It means:

> This certified snapshot cannot currently produce a Linux GUI package.

That is **not** BUILD_GRAPH failure and **not** snapshot corruption. When BUILD_GRAPH later emits a Linux desktop shell, the same authority chain applies without redesign.

REL-2C.2 must:

- Fail closed on Platform Capability Gate (non-zero exit, clear message)
- Never wrap `OraeAevara.exe` / PE binaries as a Linux AppImage payload
- Never fabricate a Linux launcher

Optional REL-2C.2 product policy (implementation detail, not redesign):

- Require a Linux desktop artifact role when shipping “full app” AppImages, **or**  
- Ship an AppImage that launches via an existing Linux shell path once BUILD_GRAPH produces it.

This design does **not** authorize BUILD_GRAPH changes inside REL-2C.1.

---

## 7. Validation philosophy

REL-2C.3 rehearsal mirrors Windows:

| Check | Expectation |
|-------|-------------|
| BUILD_GRAPH called | **No** |
| Snapshot consumed | Yes — declared `derived_from_snapshot_id` |
| Package created | Under `dist/packages/linux/` |
| SHA-256 | Recomputed bytes == manifest |
| Manifest | `orae.platform_package_manifest/v1`, `platform=linux` |
| Runtime / Bundle / Calendar / COSMOLOGY | Unchanged fingerprints |
| Fail closed | Missing/invalid snapshot, digest mismatch, tool failure → non-zero exit |

Optional smoke (when a Linux GUI artifact exists): AppImage executes / `--appimage-help` / extract-and-run sanity — **not** a science correctness test.

---

## 8. Authority preservation

| Plane | Path | Linux role |
|-------|------|------------|
| **Artifact** | `dist/artifacts/`, `dist/runtime_bundle/` | Read-only input via snapshot pins |
| **Package** | `dist/packages/linux/` | Write AppImage only |
| **Evidence** | `dist/release/platforms/linux/` | Write package manifest only |

Linux must not:

- Rewrite witnesses  
- Alter Runtime certification  
- Create snapshots  
- Sign packages (REL-1E later)  
- Collapse planes into a single “Linux build” authority  

REL-1 boundaries remain intact.

---

## 9. REL-2C roadmap

| Phase | Work |
|-------|------|
| **REL-2C.1** | Architecture (this document) |
| **REL-2C.2** | AppImage implementation (`scripts/releng/linux/`, `build_linux_release.py`) |
| **REL-2C.3** | Validation rehearsal against a real snapshot |
| **REL-2C.4** | Optional Flatpak wrapper over the **same** staged snapshot tree |

### Symmetry with Windows

```text
REL-2B
├── Portable ZIP      (portable format)
└── Installer         (native delivery format)

REL-2C
├── AppImage          (portable format)     ← start here
└── Flatpak (later)   (store/sandbox format)
```

Flatpak must not introduce a parallel release pipeline:

```text
Snapshot → shared staging → Flatpak builder
```

not

```text
Snapshot → entirely different release graph
```

### Deliberate boringness

REL-2C initially has:

- **One** package format (AppImage)  
- **One** manifest  
- **One** rehearsal  
- **One** success criterion  

No Flatpak, deb, or rpm until AppImage is solid.

---

## Files Created

| File |
|------|
| `docs/development/REL_2C1_LINUX_PACKAGE_BUILDER_DESIGN.md` |

## Files Modified

**None.**

## Provenance Chain Status

| Asset | Status |
|-------|--------|
| Runtime | **UNCHANGED** |
| Bundle | **UNCHANGED** |
| Calendar | **UNCHANGED** |
| COSMOLOGY | **UNCHANGED** |
| BUILD_GRAPH / `build_project.py` | **UNCHANGED** |
| `scripts/releng/common/` | **UNCHANGED** |
| Linux builders / AppImage tooling | **NOT CREATED** |
| Signing / CI | **NOT CREATED** |

## Success criteria checklist

| Criterion | Met? |
|-----------|------|
| Linux shown as snapshot consumer | **Yes** |
| AppImage primary; Flatpak deferred | **Yes** |
| Output/evidence paths frozen | **Yes** |
| Shared foundation reuse without `releng/common` changes | **Yes** |
| Lifecycle frozen; only AppImage step platform-specific | **Yes** |
| No executable packaging code | **Yes** |

REL-2C.1 is complete when Linux packaging is architecturally proven to be another Release Snapshot consumer requiring **no** BUILD_GRAPH changes and **no** redesign of the shared releng foundation.
