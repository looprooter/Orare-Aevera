# BUILD_GRAPH Platform Artifact Contract — Phase A Design

| Field | Value |
|-------|-------|
| **Program** | BUILD_GRAPH Platform Artifact Expansion |
| **Phase** | Phase A — Platform Artifact Contract + Architecture Design |
| **Status** | Complete (architecture) — Phase B.1 desktop implementation landed |
| **Authority** | `docs/development/BUILD_GRAPH.md` · REL-0A … REL-2C constitutions |
| **Prerequisites** | REL-1A–1E · REL-2A · REL-2A.5 · REL-2B · REL-2C.1–2C.4 |
| **Date** | 2026-07-13 |
| **Constraint** | Design constitution — implementation follows in Phase B |

---

## 0. Inherited law (frozen)

```text
BUILD_GRAPH produces certified artifacts.
Release Engineering consumes certified artifacts.
Platform builders wrap certified platform artifacts.
Platform builders never rebuild science.
```

### What remains unchanged

| Plane | Status |
|-------|--------|
| Runtime Bundle | Unchanged — single shared certified Runtime state |
| Calendar WASM | Unchanged |
| COSMOLOGY | Unchanged |
| UAEC | Unchanged |
| Frontend science/runtime behavior | Unchanged |
| `release.lock` provenance | Unchanged (continues to bind digest-linked product witnesses) |
| Runtime certification law | Unchanged |
| `scripts/releng/common/` authority model | Unchanged — still a consumer foundation |

### Why this phase exists

REL-2 Windows / Linux packaging is complete as **consumers**. They are blocked on a single BUILD_GRAPH assumption:

```text
one optional desktop_shell ≈ Windows OraeAevara.exe
```

Linux AppImage/Flatpak correctly refuse that artifact (Platform Capability Gate). The missing vocabulary is not packaging — it is **certified platform adapters** produced by BUILD_GRAPH.

---

## 1. Problem statement

### Current model

```text
dist/artifacts/
└── desktop/
    └── tauri/
        └── OraeAevara.exe

Snapshot core_artifacts:
  desktop_shell → { path, sha256, optional: true }
```

### Why it fails multi-platform

| Need | Current model |
|------|---------------|
| Linux ELF launcher | No role; PE incorrectly looks like “the” desktop shell |
| macOS `.app` bundle | No role; not a single-file shell |
| Android APK/AAB | No role; not a desktop executable |
| iOS `.app`/IPA | No role; not a desktop executable |
| Coexistence in one snapshot | Impossible — one flat key |

### Architectural leap

Introduce a **Platform Artifact Layer** inside BUILD_GRAPH:

```text
                BUILD_GRAPH

          Scientific Products
        ───────────────────────
        Runtime Bundle
        Calendar WASM
        COSMOLOGY
        UAEC
        Frontend
        release.lock / witnesses
                 │
                 ▼
      Platform Artifact Generation
                 │
     ┌───────────┼────────────┬────────────┐
     ▼           ▼            ▼            ▼
 Windows      Linux        macOS      Mobile
 desktop      desktop      .app       bundles
 shell         shell       bundle
```

**One certified Runtime Bundle. Many certified launch adapters.**

---

## 2. Platform Artifact Model

### Definition

A **platform artifact** is a certified executable, application bundle, or platform package input produced by BUILD_GRAPH that launches or hosts the **same** certified Orae Runtime state.

Platform artifacts are **not**:

- new science builds
- alternate Runtime Bundles
- alternate Calendar implementations
- alternate COSMOLOGY implementations
- Release Engineering packages (ZIP, AppImage, Flatpak, DMG, store uploads)

They are **platform adapters**.

### Adopted vocabulary

| Concept | Name | Notes |
|---------|------|-------|
| Snapshot object (top-level) | `platform_artifacts` | Replaces flat `desktop_shell` as the multi-platform container |
| Legacy flat key | `desktop_shell` | Retained for **backward-compatible reads** of old snapshots only |
| On-disk tree | `dist/artifacts/platforms/` | New BUILD_GRAPH output plane (Phase B+) |
| Legacy on-disk path | `dist/artifacts/desktop/tauri/` | Preserved during migration; may be aliased or relocated without science change |

### Artifact role IDs (canonical)

Roles are dotted identifiers: `<platform>.<kind>`.

| Role ID | Kind | Typical payload |
|---------|------|-----------------|
| `windows.desktop_shell` | Single-file GUI launcher | `OraeAevara.exe` (PE) |
| `linux.desktop_shell` | Single-file GUI launcher | `OraeAevara` (ELF) |
| `macos.application_bundle` | Native app bundle | `OraeAevara.app/` |
| `android.application_package` | Mobile package input | `.apk` and/or `.aab` |
| `ios.application_package` | Mobile package input | `.app` and/or `.ipa` |

**Decision:** Do **not** force mobile into `desktop_shell`. Mobile kinds are `application_package`. macOS uses `application_bundle` (directory tree), not `desktop_shell`.

### Snapshot shape (future)

```json
{
  "schema": "orae.release_snapshot/v1",
  "core_artifacts": {
    "calendar_wasm": { "...": "..." },
    "cosmology_bundle": { "...": "..." },
    "uaec": { "...": "..." },
    "runtime_bundle": { "...": "..." },
    "frontend": { "...": "..." },
    "platform_artifacts": {
      "windows": {
        "desktop_shell": {
          "path": "dist/artifacts/platforms/windows/desktop_shell/OraeAevara.exe",
          "sha256": "<hex>",
          "platform": "windows",
          "architecture": "x86_64",
          "kind": "desktop_shell",
          "builder": {
            "name": "build_tauri_release.py",
            "module": "BUILD_GRAPH.platform.windows"
          },
          "provenance_ref": "dist/artifacts/desktop/release.lock.json"
        }
      },
      "linux": {
        "desktop_shell": {
          "path": "dist/artifacts/platforms/linux/desktop_shell/OraeAevara",
          "sha256": "<hex>",
          "platform": "linux",
          "architecture": "x86_64",
          "kind": "desktop_shell",
          "builder": { "...": "..." },
          "provenance_ref": "..."
        }
      },
      "macos": {
        "application_bundle": {
          "path": "dist/artifacts/platforms/macos/application_bundle/OraeAevara.app/",
          "manifest_path": "...",
          "manifest_sha256": "<hex>",
          "platform": "macos",
          "architecture": "universal|arm64|x86_64",
          "kind": "application_bundle",
          "builder": { "...": "..." },
          "provenance_ref": "..."
        }
      },
      "android": {
        "application_package": {
          "path": "dist/artifacts/platforms/android/application_package/",
          "artifacts": {
            "apk": { "path": "...", "sha256": "..." },
            "aab": { "path": "...", "sha256": "..." }
          },
          "platform": "android",
          "architecture": "multi",
          "kind": "application_package",
          "builder": { "...": "..." },
          "provenance_ref": "..."
        }
      },
      "ios": {
        "application_package": {
          "path": "dist/artifacts/platforms/ios/application_package/",
          "artifacts": {
            "app": { "path": "...", "sha256_or_manifest": "..." },
            "ipa": { "path": "...", "sha256": "..." }
          },
          "platform": "ios",
          "architecture": "arm64",
          "kind": "application_package",
          "builder": { "...": "..." },
          "provenance_ref": "..."
        }
      }
    }
  }
}
```

**Schema note:** Prefer keeping `orae.release_snapshot/v1` and extending `core_artifacts` rather than inventing `v2` immediately. A future `v2` is reserved if readers cannot remain dual-mode cleanly.

---

## 3. Artifact metadata contract

Every certified platform artifact entry **must** record:

| Field | Required | Purpose |
|-------|----------|---------|
| `path` | Yes | Repo-relative path to file or bundle root |
| `sha256` **or** (`manifest_path` + `manifest_sha256`) | Yes | Content pin (files vs directory bundles) |
| `platform` | Yes | `windows` \| `linux` \| `macos` \| `android` \| `ios` |
| `architecture` | Yes | e.g. `x86_64`, `arm64`, `universal`, `multi` |
| `kind` | Yes | `desktop_shell` \| `application_bundle` \| `application_package` |
| `builder` | Yes | BUILD_GRAPH identity (`name` / `module`) |
| `provenance_ref` | Yes | Path to witness (e.g. `release.lock`, platform provenance JSON) |

Optional:

| Field | Purpose |
|-------|---------|
| `optional` | Host/build matrix may omit a platform without invalidating the whole snapshot |
| `artifacts` | Nested files for multi-output mobile packages |
| `runtime_bundle_sha256` | Explicit binding to the Runtime Bundle this launcher hosts |

**Law:** A platform artifact that does not bind (directly or via provenance) to the same Runtime Bundle digest as `core_artifacts.runtime_bundle` is not certifiable.

---

## 4. BUILD_GRAPH responsibility

### Owns (Platform Artifact Generation phase)

| Allowed | Meaning |
|---------|---------|
| Compile / link platform launchers | Tauri/native wrappers, Linux shell, macOS app assembly |
| Assemble native wrappers around **existing** Runtime Bundle | Copy/embed/reference — never rebuild science |
| Emit platform-certified files under `dist/artifacts/platforms/` | Plus provenance witnesses |
| Attach artifact metadata for Snapshotter | Paths, digests, builder identity |
| Declare which platforms were produced this run | Host capability matrix |

### Must not

| Forbidden | Owner instead |
|-----------|---------------|
| Duplicate / regenerate Runtime Bundle contents as a second science authority | Runtime Bundle stage |
| Rebuild Calendar WASM | Calendar stage |
| Rebuild COSMOLOGY | Cosmology stage |
| Alter scientific outputs under the guise of “platform needs” | Never |
| Create Release Snapshots | Snapshotter (REL-2A.5) |
| Create release packages (ZIP, AppImage, Flatpak, DMG, APK store upload) | REL-2 builders |
| Bypass Runtime certification | Runtime cert plane |

### Conceptual BUILD_GRAPH split

```text
BUILD_GRAPH Phase: Scientific Products   (unchanged authority)
BUILD_GRAPH Phase: Platform Artifact Generation   (new; adapters only)
```

Both remain **one graph** (`build_project.py` / `BUILD_GRAPH.md`). Platform generation is a **stage**, not a second production system.

### BUILD_GRAPH one-liner

> Given one certified Runtime Bundle, produce the certified launchers (and mobile package inputs) for every supported platform this host can emit.

---

## 5. Directory contract (future on-disk layout)

### Proposed canonical tree

```text
dist/artifacts/
├── wasm/                          # Calendar — UNCHANGED
├── pyodide/                       # COSMOLOGY — UNCHANGED
├── unified/                       # UAEC — UNCHANGED
├── frontend/                      # Frontend — UNCHANGED
├── desktop/                       # Legacy Windows tree (migration bridge)
│   ├── tauri/OraeAevara.exe
│   └── release.lock.json
└── platforms/                     # NEW Platform Artifact Layer
    ├── windows/
    │   └── desktop_shell/
    │       └── OraeAevara.exe
    ├── linux/
    │   └── desktop_shell/
    │       └── OraeAevara
    ├── macos/
    │   └── application_bundle/
    │       └── OraeAevara.app/
    ├── android/
    │   └── application_package/
    │       ├── *.apk (optional)
    │       └── *.aab (optional)
    └── ios/
        └── application_package/
            ├── *.app/ (optional)
            └── *.ipa (optional)
```

### Compatibility with existing planes

| Plane | Interaction |
|-------|-------------|
| `dist/artifacts/` | Platforms nest **under** artifacts; science paths stay put |
| `dist/runtime_bundle/` | Unchanged; launchers consume it |
| `dist/release/` | Snapshots / package manifests remain release evidence; not BUILD_GRAPH science |

### Migration rule (Phase A freeze)

**Do not move existing artifacts in Phase A.** Phase B may:

1. Keep writing Windows to the legacy path **and** emit/copy into `platforms/windows/desktop_shell/`, **or**
2. Relocate Windows into `platforms/windows/` with a compatibility symlink/copy at the legacy path until Snapshotter and releng cut over.

Either approach is valid; **scientific digests of Runtime / Calendar / COSMOLOGY must not change** as a side effect of relocation.

---

## 6. Snapshotter impact (design only — no code)

### Current

```text
core_artifacts.desktop_shell?  → optional single file
```

### Future

```text
core_artifacts.platform_artifacts.<platform>.<kind>
```

### Schema evolution

| Rule | Decision |
|------|----------|
| Keep schema id | Prefer `orae.release_snapshot/v1` with additive `platform_artifacts` |
| Required science cores | Unchanged: calendar, cosmology, uaec, runtime_bundle (+ cert) |
| Platform entries | **Optional per platform**; absence ≠ invalid snapshot |
| Snapshot ID inputs | Include **all present** platform artifact digests in the deterministic digest map |
| Pinning | Same as today: hash + path; refuse mutate |

### Backward compatibility

| Snapshot vintage | Reader behavior |
|------------------|-----------------|
| Legacy: `core_artifacts.desktop_shell` only | Treat as `platform_artifacts.windows.desktop_shell` **for Windows consumers** |
| New: `platform_artifacts` present | Prefer nested roles; ignore flat key if both exist and disagree → **fail closed** |
| New: Linux packaging | Require `platform_artifacts.linux.desktop_shell`; never fall back to Windows |

### Migration strategy

1. **Phase B:** BUILD_GRAPH emits Windows under both legacy and new paths (or alias). Snapshotter records `platform_artifacts.windows` **and** may still emit flat `desktop_shell` as a deprecated mirror for one transition window.
2. **Phase B:** Add Linux (+ macOS when host-capable) under `platform_artifacts`.
3. **Phase C:** Add Android/iOS contract entries (may be absent until builders exist).
4. **Deprecation:** After all REL-2 builders resolve via `platform_artifacts`, stop writing flat `desktop_shell` (reader keeps legacy support indefinitely).

### Artifact pinning rules

- Snapshotter remains **read-only** over BUILD_GRAPH outputs.
- Missing optional platforms → snapshot still valid.
- Present platform with digest mismatch on disk → Snapshotter / Packaging Gate fail closed.
- Never invent a platform artifact that BUILD_GRAPH did not emit.

---

## 7. Release Engineering impact (interfaces only)

### Law confirmation

`scripts/releng/common/` remains the shared **consumer** foundation. Architecture does not change: load snapshot → Packaging Gate → platform wrap → package manifest.

What changes later is **which snapshot field** each builder reads.

### Consumer mapping

```text
Windows (REL-2B):
  platform_artifacts.windows.desktop_shell
        │
        ▼
  portable ZIP / Inno installer

Linux (REL-2C):
  platform_artifacts.linux.desktop_shell
        │
        ▼
  AppImage / Flatpak

macOS (REL-2D, future):
  platform_artifacts.macos.application_bundle
        │
        ▼
  DMG / notarization later

Android (REL-2E, future):
  platform_artifacts.android.application_package
        │
        ▼
  store / sideload packaging later

iOS (REL-2F, future):
  platform_artifacts.ios.application_package
        │
        ▼
  IPA / App Store packaging later
```

### Platform Capability Gate (evolution)

Current Linux gate (REL-2C.2):

```text
valid snapshot ∧ desktop_shell is Linux-runnable
```

Future (generalized):

```text
A snapshot is packaging-capable for platform P iff:

  1. required platform artifact role for P exists in the snapshot
  2. AND artifact digest matches on-disk bytes
  3. AND artifact kind/platform fields match P
  4. AND Runtime certification status satisfies the packaging track
  5. AND (for desktop) binary/bundle format is native to P
```

**Hard rule:** Linux packaging must **never** fall back to Windows. macOS must never fall back to Linux/Windows. No cross-platform wrap.

### Staging

Shared staging (`stage_portable_tree` and successors) should eventually accept an explicit `ArtifactRef` for the platform shell rather than assuming a single `desktop_shell` key. That is a **REL-2 implementation follow-up**, not a Phase A code change.

---

## 8. Platform capability declarations

### Snapshot validity vs packaging capability

| Concept | Meaning |
|---------|---------|
| **Valid snapshot** | Science cores + cert rules pass; may lack any/all platform adapters |
| **Packaging-capable for P** | Valid snapshot **and** required `platform_artifacts.P.*` present and verified |

Examples:

| Situation | Snapshot valid? | Windows pack? | Linux pack? |
|-----------|-----------------|---------------|-------------|
| Windows shell only (today) | Yes | Yes | No (Capability Gate) |
| Windows + Linux shells | Yes | Yes | Yes |
| Science only, no platforms | Yes (if cores ok) | No | No |
| Linux shell present but PE at path | No / Gate fail | — | Fail closed |

### Host build matrix (BUILD_GRAPH)

BUILD_GRAPH may emit a subset of platforms per host:

| Host | Expected emitters (Phase B+) |
|------|------------------------------|
| Windows | `windows.desktop_shell` (required for desktop track); Linux/macOS may be absent |
| Linux | `linux.desktop_shell`; Windows/macOS may be absent unless cross-compile is explicitly certified later |
| macOS | `macos.application_bundle`; others optional |

Cross-compilation is **out of scope** for the first implementation unless separately certified. Prefer native host emission.

---

## 9. Testing strategy (future — not implemented here)

| Test class | Intent |
|------------|--------|
| Artifact presence | Snapshot with/without each platform role |
| Artifact hash validation | Tamper platform binary → Packaging Gate fail |
| Platform mismatch rejection | Windows PE offered to Linux builder → Capability Gate exit 2 |
| Snapshot round-trip | Create snapshot → load → resolve `platform_artifacts.linux.desktop_shell` |
| Legacy compatibility | Old `desktop_shell` maps to Windows only |
| Dual-key conflict | Flat + nested disagree → fail closed |
| BUILD_GRAPH authority | Platform stage does not rewrite Runtime Bundle / Calendar / COSMOLOGY digests |
| Releng non-invocation | Platform builders still never call `build_project.py` |

---

## 10. Explicit non-goals (Phase A)

Do **not** in this phase:

- Modify `build_project.py` / Tauri / native toolchains
- Create Linux binaries, macOS bundles, or mobile packages
- Modify Snapshotter or `releng.common.snapshot`
- Modify AppImage / Flatpak / Windows builders
- Change Runtime Bundle, Calendar, or COSMOLOGY
- Implement DMG, Flathub, Play Store, or App Store publishing
- Cross-compile matrices

---

## 11. Remaining implementation phases

| Phase | Scope |
|-------|-------|
| **A (this doc)** | Contract + architecture — **complete** |
| **B** | Desktop platform artifact generation: preserve/reclassify Windows; add Linux shell; add macOS `.app`; update Snapshotter + snapshot reader for coexistence |
| **C** | Mobile artifact contracts + Android/iOS scaffolding (BUILD_GRAPH knows the roles; store packaging later) |
| **Follow-on** | New multi-platform snapshot → re-run REL-2C.3.5 / Flatpak validation → real AppImage + Flatpak; later macOS/mobile REL builders |

### Success condition (Phase A)

Phase A is complete when Orae has a **frozen, platform-independent artifact contract** allowing BUILD_GRAPH to later produce Windows, Linux, macOS, Android, and iOS launch artifacts **without changing scientific authority**.

---

## 12. Architecture decisions (summary)

| # | Decision |
|---|----------|
| D1 | Introduce **Platform Artifact Layer** as a BUILD_GRAPH stage, not a REL redesign |
| D2 | Replace flat `desktop_shell` with nested `platform_artifacts.<platform>.<kind>` |
| D3 | Keep mobile as `application_package`, macOS as `application_bundle`, desktop as `desktop_shell` |
| D4 | One shared Runtime Bundle; launchers are adapters only |
| D5 | On-disk home: `dist/artifacts/platforms/` without moving science trees |
| D6 | Snapshots remain valid without all platforms; packaging capability is per-platform |
| D7 | Legacy `desktop_shell` readable as Windows-only during migration |
| D8 | No cross-platform fallback in any REL-2 builder |
| D9 | `releng.common` stays consumer-only; field resolution updates come in Phase B |
| D10 | Prefer additive `orae.release_snapshot/v1` over immediate schema bump |

---

## 13. Deliverable checklist

| Item | Status |
|------|--------|
| Files created | `docs/development/BUILD_GRAPH_PLATFORM_ARTIFACT_CONTRACT_DESIGN.md` |
| Files modified | None (design-only) |
| Artifact schema decision | `platform_artifacts` nested roles (§2–3) |
| Snapshot migration strategy | Dual-read + optional deprecated flat mirror (§6) |
| BUILD_GRAPH boundary confirmation | Adapters only; science planes frozen (§4) |
| REL-2 implications | Capability Gate generalizes; consumers bind to platform-specific roles (§7) |
| Remaining phases | B desktop · C mobile · then real Linux packaging rerun (§11) |
