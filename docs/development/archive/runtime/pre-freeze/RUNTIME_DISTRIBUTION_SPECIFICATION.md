<!-- HISTORICAL_ARCHIVE_NOTICE -->
> # Historical Archive Notice
>
> This document describes a prior Runtime development state.
>
> It is preserved for provenance and engineering history.
>
> It is **NOT** authoritative for Runtime 1.0.
>
> Current Runtime authority: [`docs/runtime/README.md`](../../../../runtime/README.md)

---
# Runtime Distribution Specification

**Status:** Canonical Â· OBS-3C implementation reference  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Prerequisites:** [RUNTIME_ARTIFACT_SPECIFICATION.md](./RUNTIME_ARTIFACT_SPECIFICATION.md) (OBS-3B)

This document describes **how Orae assembles and stages** Executable Runtime Bundles. For bundle semantics, see RUNTIME_ARTIFACT_SPECIFICATION.md. For manifest fields, see RUNTIME_BUNDLE_FORMAT.md.

---

## 1. Purpose

OBS-3C implements the distribution layer defined in OBS-3B:

```
Build  â†’  Distribution  â†’  Shell  â†’  ResolvedRuntimeBundle  â†’  Substrate (OBS-3D)
```

Runtime 1.0, backend contracts, and substrate interfaces are **unchanged**. Only artifact assembly and shell staging are new.

---

## 2. Distribution Layers

| Layer | Owner | Responsibility |
|-------|-------|----------------|
| **Build** | `scripts/build/*`, `buildlib/*` | Produce immutable artifacts under `dist/artifacts/` |
| **Distribution** | `buildlib/runtime_bundle.py` | Assemble `dist/runtime_bundle/`, emit manifest + witnesses |
| **Shell** | Expo, static export, Tauri | Stage `runtime_bundle/` into shell-specific roots |
| **Substrate** | WASM / Pyodide (OBS-3D) | Consume `ResolvedRuntimeBundle` â€” no path discovery |

---

## 3. Pipeline Integration

### 3.1 Full production build

`scripts/build/build_project.py`:

1. WASM build â†’ mobile stage â†’ cosmology bundle
2. `assemble_unified_bundle()` + `mirror_unified_to_expo()` (UAEC preserved)
3. **`assemble_runtime_bundle()`** + **`stage_all_shell_bundles()`**
4. Static frontend export â†’ UAEC frontend mirror â†’ **web runtime bundle stage**
5. Tauri build â†’ desktop mirror
6. Release lock + validation gates

### 3.2 Standalone assembly

```bash
poetry run python scripts/build/assemble_runtime_bundle.py
poetry run python scripts/build/assemble_runtime_bundle.py --shell expo
poetry run python scripts/build/assemble_runtime_bundle.py --parity-check
```

### 3.3 Inputs

| Input | Path |
|-------|------|
| WASM engine | `dist/artifacts/wasm/engine.wasm` |
| UAEC unified | `dist/artifacts/unified/` |
| Cosmology bundle | `dist/artifacts/pyodide/cosmology_bundle.zip` |
| Pyodide npm pin | `AstroApp/node_modules/pyodide@0.27.7` |

### 3.4 Outputs

| Output | Path |
|--------|------|
| Canonical bundle | `dist/runtime_bundle/` |
| Expo staging | `AstroApp/assets/runtime_bundle/` |
| Web staging | `dist/artifacts/frontend/assets/runtime_bundle/` |
| Desktop staging | `dist/artifacts/desktop/assets/runtime_bundle/` |

---

## 4. RuntimeBundleBuilder API

Module: `buildlib/runtime_bundle.py`

| Method | Role |
|--------|------|
| `assemble_bundle()` | Build canonical tree from UAEC + staged Pyodide |
| `generate_manifest()` | Write `manifest.json` |
| `bind_witnesses()` | Write `witnesses/bundle_manifest.sha256` |
| `verify_completeness()` | Enforce S17, S19 (all members + provenance) |
| `stage_shell_bundle(shell)` | Copy canonical bundle to shell root (S18) |
| `resolve_bundle(shell)` | Emit `ResolvedRuntimeBundle` descriptor for OBS-3D |

Convenience:

- `assemble_runtime_bundle()`
- `stage_all_shell_bundles()`
- `assert_shell_bundle_parity()` (S20)

---

## 5. Pyodide Runtime Staging

Module: `buildlib/pyodide_runtime.py`

Build-time only:

1. Pin version `0.27.7` (matches `AstroApp/package.json`)
2. Stage official browser `indexURL` members from npm (OBS-3G2 Phase 2):
   `pyodide.js`, `pyodide.asm.js`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json`
3. Compatibility aliases (temporary): `pyodide.wasm` (= `pyodide.asm.wasm`), extract `stdlib/`, `wheels/pyodide-lock.json`
4. Emit `pyodide_runtime_provenance.json` with per-file SHA256 (no untracked files)

CDN fetch is a **build fallback** only when npm package is absent. Certified shells must consume staged files (OBS-3D).

---

## 6. UAEC Relationship (Option B)

UAEC (`orae-uaec/v1`) remains the calendar package assembly format. Runtime Bundle is the **superset**:

```
Runtime Bundle
 â”œâ”€â”€ UAEC Calendar Package  â†’ engines/calendar/
 â””â”€â”€ Cosmology Engine Package â†’ engines/cosmology/
```

`assemble_unified_bundle()` and `validate_uaec_export()` are **not** replaced.

---

## 7. Invariants Enforced

| ID | Enforcement |
|----|-------------|
| S16 | `resolve_bundle()` provides paths; substrates not updated in OBS-3C |
| S17 | `verify_completeness()` + provenance asserts |
| S18 | `stage_shell_bundle()` owns shell paths |
| S19 | Completeness check requires Pyodide + cosmology + WASM |
| S20 | `bundle_content_tree_hash()` + `assert_shell_bundle_parity()` |

---

## 8. Explicit Non-Goals (OBS-3C)

- Substrate bundle injection (OBS-3D)
- Removal of legacy `/assets/*` substrate paths (OBS-3D)
- Offline certification suite (OBS-3E)
- Runtime ABI changes

---

## 9. Cross-References

| Document | Role |
|----------|------|
| [RUNTIME_ARTIFACT_SPECIFICATION.md](./RUNTIME_ARTIFACT_SPECIFICATION.md) | Target architecture (OBS-3B) |
| [RUNTIME_BUNDLE_FORMAT.md](./RUNTIME_BUNDLE_FORMAT.md) | Manifest + layout reference |
| [RUNTIME_ARTIFACT_AUDIT.md](../development/RUNTIME_ARTIFACT_AUDIT.md) | Pre-3C reality (OBS-3A) |
