# REL-1A — Release Architecture Audit

| Field | Value |
|-------|-------|
| **Program** | REL-1 — Release Infrastructure 1.0 |
| **Phase** | REL-1A — Release Architecture Audit |
| **Status** | Complete (read-only) |
| **Authority** | Runtime 1.0 Certified (R-5F) |
| **Prerequisites** | REL-0A · REL-0B · Runtime / Calendar / COSMOLOGY frozen |
| **Date** | 2026-07-12 |
| **Constraint** | Discovery only — no implementation, cleanup, or refactoring |

---

## Executive Summary

Orae Aevara today produces a **certified desktop artifact tree**, not an installer or multi-platform release package.

| Question | Answer |
|----------|--------|
| Authoritative build entry | `scripts/build/build_project.py` |
| Production authority document | `docs/development/BUILD_GRAPH.md` (partially stale vs live code) |
| What `build_project.py` ends at | `dist/artifacts/desktop/` (+ Runtime Bundle + witnesses + optional certs) |
| Installer / `dist/packages/` | **Empty reserved slots** — Installer V2 not begun |
| Core vs platform | **Mostly established**: engines assembled once; Tauri is a shell wrapper |
| Ready for REL-1B design? | **Yes** |

**Release readiness today:** artifact-complete through desktop + Runtime Bundle + provenance; **distribution-package incomplete**.

---

## Current Build Graph Reality

### Authoritative entry point

```text
poetry run python scripts/build/build_project.py
# wrapper: scripts/build_project.py → scripts/build/build_project.py
```

Retired aliases (`build_release_all.py`) refuse execution (REL-0B).

### Actual production chain (from `build_project.py`)

```text
Source (COSMOLOGY / CALENDAR / AstroApp / tauri / contracts)
        │
        ▼
scripts/build/build_project.py
        │
        ├─ 1  build_wasm_engine.py
        │       → dist/artifacts/wasm/engine.wasm          [Calendar backend]
        │       (+ artifact_pack, golden, freeze/aevara locks)
        │
        ├─ 2  stage_mobile_wasm.py
        │       → AstroApp/assets/wasm/                   [mobile mirror]
        │
        ├─ 3  buildlib.pyodide_bundle.build_cosmology_bundle()
        │       → dist/artifacts/pyodide/cosmology_bundle.zip
        │         dist/artifacts/pyodide/.orae-cosmology-bundle-provenance.json
        │
        ├─ 4  assemble_unified_bundle()                   [UAEC]
        │       → dist/artifacts/unified/
        │
        ├─ 5  mirror_unified_to_expo()
        │       → AstroApp/assets/ (wasm, manifests, packs)
        │
        ├─ 6  assemble_runtime_bundle(rebuild=True)       [Executable Runtime Bundle]
        │       → dist/runtime_bundle/                    [canonical]
        │
        ├─ 7  stage_all_shell_bundles()
        │       → Expo / web / desktop Runtime Bundle copies
        │
        ├─ 8  build_static_frontend.py --runtime-mode release
        │       → dist/artifacts/frontend/                [+ FPR]
        │
        ├─ 9  build_tauri_release.py
        │       → tauri/src-tauri/target/release/*.exe
        │       → dist/artifacts/desktop/tauri/OraeAevara.exe
        │
        ├─10  mirror UAEC + restage desktop Runtime Bundle
        │
        ├─11  assemble_release_lock()
        │       → dist/artifacts/desktop/release.lock.json
        │
        ├─12  Runtime certification (unless ORAE_SKIP_CERTIFY)
        │       → dist/runtime_certification/runtime_certification.json
        │       + Pyodide browser cold-boot certify
        │
        └─13  Artifact verify (unless ORAE_SKIP_ARTIFACT_VERIFY)
                → dist/ci/current/*.json
```

**END of production authority:** desktop artifact tree + Runtime Bundle + witnesses.  
**Not produced:** installers, AppImage/Flatpak/DMG/APK/IPA under `dist/packages/`.

### Does `BUILD_GRAPH.md` match reality?

| Claim | Reality |
|-------|---------|
| WASM → mobile → pyodide → UAEC → frontend → Tauri | **Mostly true** |
| Omits Runtime Bundle assemble/stage | **Gap** — live and first-class |
| “No certification / no staging / no manifests” | **Stale** — cert + RB staging + many manifests run by default |
| Artifact ownership table | Good for wasm/pyodide/frontend/desktop; **missing** `dist/runtime_bundle/` |
| “END — no further steps” | **Incomplete** — cert + artifact verify follow Tauri |

**Law for REL-1 design:** treat `build_project.py` + `buildlib/dist_layout.py` as factual authority until REL-1B redraws `BUILD_GRAPH.md` (docs-only; not this phase).

### Dead CLI flags

`--skip-windows/--skip-linux/--skip-android/--skip-ios/--skip-gate/--allow-missing-eas` are parsed but **not wired** into `build_project()` — leftover installer-era surface.

---

## Artifact Inventory

### Classification key

| Class | Meaning |
|-------|---------|
| **Core** | Shared science / contract substrate |
| **Calendar** | Calendar WASM / packs |
| **COSMOLOGY** | Cosmology Pyodide backend |
| **Runtime** | Executable Runtime Bundle |
| **Frontend** | Static UI export |
| **Platform shell** | OS-native wrapper around certified artifacts |
| **Distribution** | Installers / store packages / finished packages |

### Complete table

| Artifact | Producer | Consumer | Class | Platform dependency |
|----------|----------|----------|-------|---------------------|
| `dist/artifacts/wasm/engine.wasm` | `build_wasm_engine.py` | UAEC, RB, shells | Calendar | Independent |
| `wasm/calendar/artifact_pack.json` | `pack_wasm_calendar_artifact.py` | UAEC | Calendar | Independent |
| `dist/artifacts/pyodide/cosmology_bundle.zip` | `pyodide_bundle.py` | UAEC, RB, frontend | COSMOLOGY | Independent |
| `.orae-cosmology-bundle-provenance.json` | `pyodide_bundle.py` | Witnesses / RB | COSMOLOGY | Independent |
| `dist/artifacts/unified/*` (UAEC) | `uaec.assemble_unified_bundle` | Shell mirrors | Core assembly | Independent |
| `uaec_manifest.json` | UAEC assemble | Validation | Core | Independent |
| `dist/runtime_bundle/` | `assemble_runtime_bundle` | Expo/web/desktop copies | Runtime | Independent payload |
| Shell Runtime Bundle copies | `stage_*_runtime_bundle` | Expo / web / Tauri | Runtime mirror | Per-shell copy |
| `AstroApp/assets/wasm/*` | `stage_mobile_wasm` + UAEC mirror | Expo / EAS | Calendar mirror | Mobile input |
| `dist/artifacts/frontend/` | `build_static_frontend.py` | Tauri embed | Frontend | Independent UI |
| `.orae-frontend-provenance.json` (FPR) | frontend build | `release.lock` | Frontend witness | Independent |
| Tauri cargo binary | `tauri build` | Desktop stage | Platform shell | Windows (dev host) |
| `.orae-tauri-embed-stamp.json` (TER) | Tauri build | `release.lock` | Platform shell witness | Desktop |
| `dist/artifacts/desktop/tauri/OraeAevara.exe` | `build_tauri_release.py` | End-user desktop run | Platform shell | Desktop |
| `dist/artifacts/desktop/release.lock.json` | `assemble_release_lock` | Launch identity | Product identity | Desktop product |
| `dist/runtime_certification/runtime_certification.json` | `certify_runtime.py` | Gate | Runtime cert | Independent proof |
| `dist/ci/current/*.json` | artifact validators | Reports | CI evidence | Independent |
| `contract/freeze/*`, `contract/temporal/*` | Updated during WASM | Engine identity | Core | Independent |
| `contract/release/*` | Frozen historical | Tests / forensics | Distribution remnant | **Not build-emitted** |
| `contract/installer/*`, `contract/update/*` | Frozen / policy JSON | No live producer | Placeholder / remnant | **Not build-emitted** |
| `dist/packages/installer|portable/` | Skeleton only | Reserved V2 | Distribution | **Empty** |
| `packaging/windows/OraeAevara.ico` | Seed asset | Future V2 | Distribution seed | Windows icon only |

### Layers (conceptual model observed)

```text
Source
  │
  ▼
BUILD_GRAPH / build_project.py     ← sole production build authority
  │
  ▼
Artifact Layer
  • Calendar WASM
  • Cosmology bundle
  • UAEC
  • Runtime Bundle
  • Frontend export
  • Witnesses (FPR / TER / release.lock / RB manifests)
  │
  ▼
Platform Packaging Layer           ← PARTIAL (Tauri desktop only)
  • OraeAevara.exe + staged desktop tree
  │
  ▼
Installer Layer                    ← ABSENT (V1 archived; V2 not begun)
  │
  ▼
Distribution Layer                 ← ABSENT (dist/packages empty; no publish CI)
```

---

## Platform Boundary Analysis

### Platform-independent (Core Artifact)

Already assembled once and reused:

- Calendar WASM + calendar artifact pack  
- Cosmology Pyodide bundle + provenance  
- UAEC unified export  
- Executable Runtime Bundle (`dist/runtime_bundle/`)  
- Static frontend export  
- Contract freeze / temporal locks  
- Runtime certification proofs  

These must remain owned by **BUILD_GRAPH / `build_project.py`**. Platform builders must **consume**, never recompute science.

### Platform-specific (Platform Shell) — today

| Platform | Exists today | Missing |
|----------|--------------|---------|
| **Windows desktop** | Tauri `.exe` under `dist/artifacts/desktop/tauri/` | Installer, shortcuts, registry, Start Menu |
| **Linux** | None in production chain | AppImage / Flatpak / `.desktop` (templates archived in REL-0B) |
| **macOS** | None in production chain | `.app` / `.dmg` / notarization |
| **Android** | Expo asset staging + EAS profiles | APK/AAB emission into `dist/packages/` |
| **iOS** | Expo asset staging + EAS profiles | IPA / App Store package into `dist/packages/` |

### Separation verdict

| Question | Verdict |
|----------|---------|
| Does core vs shell separation exist? | **Yes, for desktop** — engines in artifacts/RB; Tauri wraps frontend |
| Must REL establish it? | **Extend** the pattern to installers and other platforms; do not invent a second science build |
| Does any platform script own science? | **No** in the live production chain |

**Permanent rule (design observation for REL-1B):**

```text
build_project.py     → produces Core Artifact Layer
build_*_release.py   → wraps already-certified artifacts (REL-2)
```

Never:

```text
build_windows.py → recalculates Calendar / Cosmology
```

---

## Existing Release Infrastructure

### Active (live build chain)

| Mechanism | Role |
|-----------|------|
| `buildlib/dist_layout.py` | Canonical `dist/artifacts/` + `dist/runtime_bundle/` + reserved `dist/packages/` |
| UAEC manifests | Unified export integrity |
| Runtime Bundle manifest + witnesses | Executable distribution unit |
| FPR | Frontend provenance |
| TER | Tauri embed stamp |
| `release.lock.json` | Desktop product identity (Calendar + Cosmology digests) |
| Runtime certification | Architecture/instance proof gate |
| Artifact validators | Post-build integrity reports |
| `buildlib/v1_retired.py` | Blocks resurrecting Installer V1 |

### Historical / placeholder (do not treat as live producers)

| Path | Assessment |
|------|------------|
| `contract/release/aevaran_release_certificate.json` | Frozen snapshot; hashes may lag live builds |
| `contract/release/distribution.lock.json` | Frozen multi-platform lock remnant |
| `contract/installer/installer_runtime_contract.json` | Declarative remnant; no live installer consumer |
| `contract/update/*` | Policy/registry JSON; tooling archived |
| `release/` Python package | CLEAN-17 **shims** to `buildlib/` — not a second build system |
| `AstroApp/assets/distribution/runtime_manifest.json` | Stale V1-era; no live UI references found |

### Lessons from Runtime certification (carry into REL)

1. **Architecture identity ≠ build instance** — certificates record a birth instance; later rebuilds may differ in digests while remaining Architecture 1.0.  
2. **One assembly authority** — Runtime Bundle is assembled once, then copied to shells.  
3. **Witnesses accompany payloads** — FPR/TER/`release.lock`/RB witnesses are the product integrity language today.  
4. **Release Engineering must consume certified artifacts**, not become a parallel Runtime.

---

## Missing Release Infrastructure

| Gap | Future owner |
|-----|----------------|
| `release_manifest.json` schema for packaged releases | REL-1B |
| Permanent release tree under `dist/packages/` (or designed `release/` consumer tree) | REL-1D design → REL-2+ |
| Windows installer wrapping desktop artifacts | REL-2 |
| Linux AppImage/Flatpak builders | REL-2 |
| macOS `.app`/`.dmg` (+ notarization strategy) | REL-1E / REL-2 |
| Android/iOS package landing in release tree | REL-2 (peer to EAS) |
| Unified `build_release.py` orchestrator | REL-3 |
| Release certificate + GitHub publish pipeline | REL-4 |
| Update-channel live tooling | Optional post-REL-4 |
| BUILD_GRAPH rewrite matching Runtime Bundle + cert stages | REL-1B (docs) |

---

## Architectural Recommendations (design only)

1. **Freeze a two-layer model**  
   - **Core Artifact Layer** = everything `build_project.py` already produces.  
   - **Platform Packaging Layer** = REL-2 wrappers only.

2. **Keep one production graph**  
   Never add `INSTALLER_BUILD_GRAPH.md` as competing authority. Extend `BUILD_GRAPH.md` documentation to describe post-artifact packaging as a **consumer** of BUILD_GRAPH outputs.

3. **Product unit today**  
   Treat `dist/artifacts/desktop/` + `release.lock.json` + embedded Runtime Bundle as the current shippable desktop unit. Installers wrap that unit.

4. **Reserve `dist/packages/`**  
   Already in `dist_layout.py` — natural landing zone for finished platform packages without inventing a second science tree.

5. **Reject installer-specific source trees**  
   No `installer/{runtime,calendar,cosmology}/` duplicates.

6. **Separate certificate families**  
   - Runtime certification (already exists)  
   - Future **Release** certification (platform packages) — new, not a rewrite of science  

7. **Mobile as peer pipeline**  
   Expo/EAS already consumes staged assets; REL-2 should define how APK/IPA land in `dist/packages/`, not re-stage science inside platform scripts.

8. **Redraw BUILD_GRAPH in REL-1B**  
   Document Runtime Bundle + certification honestly so design does not inherit CLEAN-16 “minimal” understatements.

---

## REL-1B Readiness

### Is the repository sufficiently understood to design Release Infrastructure 1.0?

**Yes.**

Facts required for design are known:

- Sole build authority and its real outputs  
- Core vs platform boundary on desktop  
- Existing witness/certificate vocabulary  
- Explicit absences (installers, packages, publish)  
- Reserved directories and retired V1 surface  

### REL-1B should design (next)

- Release philosophy & permanent rules  
- `release_manifest` schema (describes artifacts; builds nothing)  
- Platform boundary contracts  
- Future directory architecture (`dist/packages/` or equivalent consumer tree)  
- Certification strategy for packaged releases  
- Explicit REL-2 builder interfaces  

### Not ready yet (correctly deferred)

- Any `build_windows_release.py` implementation  
- Signing / notarization execution  
- GitHub Releases automation  

---

## Integrity Confirmation

| Asset | Status |
|-------|--------|
| Runtime | **UNCHANGED** |
| Bundle | **UNCHANGED** |
| Witness | **UNCHANGED** |
| Calendar | **UNCHANGED** |
| COSMOLOGY | **UNCHANGED** |
| Scientific behavior | **UNCHANGED** |
| Build authority | **UNCHANGED** |
| Installer V2 | **Not created** |
| Release builders | **Not created** |

This phase produced **knowledge only**: `docs/development/REL_1A_RELEASE_ARCHITECTURE_AUDIT.md`.

---

## Success Criteria Checklist

| Criterion | Met? |
|-----------|------|
| Current artifact production fully understood | **Yes** |
| Build authority clearly identified | **Yes** — `build_project.py` |
| Core/platform boundaries documented | **Yes** |
| Future Release Engineering has factual foundation | **Yes** |
| No release implementation begun | **Yes** |

---

## Next phase

**REL-1B — Release Contract Design**  
Design `release_manifest` and related contracts from this inventory. Still no installers.
