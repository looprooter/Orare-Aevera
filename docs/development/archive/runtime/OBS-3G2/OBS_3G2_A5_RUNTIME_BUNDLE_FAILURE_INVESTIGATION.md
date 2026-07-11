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
# OBS-3G2-A.5 â€” Runtime Bundle Failure Investigation

**Phase:** OBS-3G2-A.5 (Investigation Only)  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Complete â€” no code changes  
**Date:** 2026-07-10  
**Evidence build:** terminal session after OBS-3G2-A (`build_project.py` â†’ release parity failure)

---

## Executive verdict

| Question | Answer |
|----------|--------|
| Which artifact is canonical? | `dist/runtime_bundle/` (produced by `RuntimeBundleBuilder.assemble_bundle`) |
| Which artifact does Runtime execute? | Shell-specific staged copy (see Â§G2-A.5.2) |
| Which witness fails? | **First failure: bundle tree witness** â†’ `BUNDLE_IDENTITY_MISMATCH` |
| Which file differs (parity)? | Not the frontend WASM bytes â€” **`aevara_state` wasm hash is stale** |
| Post-witness mutation? | **Yes** â€” `witnesses/release.lock.json` copied **after** digest bind |
| Same root cause for both failures? | **Related, not identical** (shared theme: stale cross-artifact state; different mechanisms) |

Runtime 1.0 verification logic is behaving correctly. The build/orchestration layer is delivering a tree that cannot satisfy the frozen witness contract and a release-parity conjunction that cannot pass while `aevara_state.lock.json` lags the live engine.

---

## G2-A.5.1 â€” Runtime Bundle ownership graph

```
dist/artifacts/wasm/engine.wasm          â† build_wasm_engine.py (canonical WASM bytes)
        â”‚
        â–¼
dist/artifacts/unified/                  â† assemble_unified_bundle() (UAEC)
        â”‚
        â–¼
dist/runtime_bundle/                     â† RuntimeBundleBuilder.assemble_bundle()
        â”‚                                    bind_witnesses() HERE
        â”‚                                    âš  then may copy release.lock.json (post-bind)
        â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
        â–¼                  â–¼                 â–¼                    â–¼
AstroApp/assets/      dist/artifacts/   dist/artifacts/     (intended)
  runtime_bundle/       frontend/         desktop/           consumer:
  (EXPO stage)          assets/           assets/            RuntimeBootstrap
                        runtime_bundle/   runtime_bundle/    per shell
                        (WEB stage)       (DESKTOP stage)
```

| Location | Creation step | Later modification | Final consumer |
|----------|---------------|--------------------|----------------|
| `dist/runtime_bundle/` | `build_project`: `assemble_runtime_bundle()` (rebuild=True) | **Re-assembled** in `build_static_frontend` via `assemble_bundle(rebuild=False)` | Source for shell staging |
| `AstroApp/assets/runtime_bundle/` | `stage_all_shell_bundles()` â†’ EXPO | **Not re-staged** after frontend re-assemble â†’ can lag canonical manifest/witness | Expo / Node tests (`resolveExpoBundleRoot`) |
| `dist/artifacts/frontend/assets/runtime_bundle/` | Early stage, then **wiped** by Expo export, then re-staged in `build_static_frontend` | Matches canonical after frontend step | Web bootstrap (`/assets/runtime_bundle`) |
| `dist/artifacts/desktop/assets/runtime_bundle/` | Early `stage_all_shell_bundles()` DESKTOP | **Destroyed** by `stage_desktop_tauri_tree()` `rmtree(out)` â€” **never re-staged** in current `build_project` | Desktop bootstrap (missing after full build) |

**Authoritative rule (intended):** `dist/runtime_bundle/` is canonical; shell trees are copies.  
**Observed rule (actual):** canonical is mutated mid-build (`rebuild=False`); EXPO copy is not refreshed; DESKTOP copy is deleted by Tauri staging.

---

## G2-A.5.2 â€” RuntimeBootstrap load paths

```
bootstrapRuntime()
  â†’ resolveShellRuntimeBundle(shell)
  â†’ validateResolvedRuntimeBundle()
  â†’ verifyRuntimeBundleIntegrity()   // first failing gate today
  â†’ recordRuntimeAttestation()
```

| Shell | Resolution | Filesystem / URL root |
|-------|------------|------------------------|
| **expo** | `resolveExpoRuntimeBundle` | Node/tests with `repoRoot`: `AstroApp/assets/runtime_bundle`. App: `@/assets/runtime_bundle` (Metro packager) |
| **web** | `resolveWebBundle` / repoRoot override | Runtime URL: `/assets/runtime_bundle`. Tests with `repoRoot`: `dist/artifacts/frontend/assets/runtime_bundle` |
| **desktop** | `resolveDesktopBundle` / repoRoot override | Same URL contract as web under Tauri: `/assets/runtime_bundle`. Tests with `repoRoot`: `dist/artifacts/desktop/assets/runtime_bundle` (**absent after current full build**) |

Default Node test shell detection returns **expo**.

---

## G2-A.5.3 â€” Witness verification report

Instrumentation (read-only; same checks as `RuntimeBundleVerifier`, no bypass):

| Stage | Canonical | Expo | Web | Desktop |
|-------|-----------|------|-----|---------|
| manifest present | PASS | PASS | PASS | **MISSING ROOT** |
| **bundle tree witness** | **FAIL** `BUNDLE_IDENTITY_MISMATCH` | **FAIL** | **FAIL** | n/a |
| calendar member hashes | PASS | PASS | PASS | n/a |
| cosmology zip hash | PASS | PASS | PASS | n/a |
| pyodide provenance | PASS (520 files) | PASS | PASS | n/a |

**First failing stage:** `bundle_tree_witness` â†’ semantic `Bundle identity mismatch.`  
Wrapped by policy as: `Runtime integrity verification failed. Bundle identity mismatch.`

Member-level integrity is fine. The whole-tree identity digest does not match `witnesses/bundle_manifest.sha256`.

Example (canonical):
- recorded: `0b427d0fâ€¦`
- recomputed: `de7f8cbdâ€¦` (TS algorithm)

---

## G2-A.5.4 â€” Build timeline & mutations

From the observed successful-through-Tauri build log:

| Step | Action | `runtime_bundle` effect |
|------|--------|-------------------------|
| 1 | `build_wasm_engine` | New canonical WASM `25661bbcâ€¦` |
| 2 | `stage_mobile_wasm` | Updates `AstroApp/assets/wasm` + `wasmManifest` (not runtime_bundle) |
| 3 | cosmology zip + UAEC assemble + expo UAEC mirror | Feeds unified inputs |
| 4 | `assemble_runtime_bundle()` + `stage_all_shell_bundles()` | Creates canonical + EXPO/WEB/DESKTOP copies; **binds witnesses** |
| 5 | `build_static_frontend` Expo export | **Wipes** `dist/artifacts/frontend/**` (destroys early WEB stage) |
| 6 | `_stage_wasm_in_export` | Syncs `engine*.wasm` under frontend export (runtime_bundle not present yet) |
| 7 | UAEC mirror to frontend | Legacy assets only |
| 8 | `assemble_bundle(rebuild=False)` + `stage_shell_bundle(WEB)` | **Mutates canonical**; rebinds witnesses; restages WEB only |
| 9 | `build_project` UAEC mirror frontend again | Legacy assets only |
| 10 | `build_tauri_release` / `stage_desktop_tauri_tree` | **`rmtree` desktop out** â†’ deletes DESKTOP runtime_bundle |
| 11 | UAEC mirror desktop | Legacy assets only â€” **no runtime_bundle restage** |
| 12 | `assemble_release_lock` | **FAILS** parity (see Â§G2-A.5.5) |

### Post-witness mutation (confirmed in source)

`RuntimeBundleBuilder.bind_witnesses()`:

1. Compute digest over bundle files  
2. Write `witnesses/bundle_manifest.sha256`  
3. **Then** `shutil.copy2(ARTIFACT_DESKTOP/release.lock.json â†’ witnesses/release.lock.json)` if present  

That is an **unintended** post-bind tree mutation. Current disk state proves it:

- Bundle contains `witnesses/release.lock.json`
- `dist/artifacts/desktop/release.lock.json` is **absent** (parity never wrote a new one; Tauri staging wiped desktop)

### Additional witness self-inconsistency (rebuild=False)

Python exclude check:

```python
if rel == BUNDLE_WITNESS_NAME:  # "bundle_manifest.sha256"
```

Live relative path is `witnesses/bundle_manifest.sha256`, so on `rebuild=False` the **previous witness file is included in the new digest**, then overwritten. TS verification correctly excludes `witnesses/bundle_manifest.sha256`. This alone makes rebound witnesses fail verification after a non-wipe re-assemble.

### Expo vs canonical (live)

Same file set (532 files). Content differs only in:

- `manifest.json` (new `bundle_id` / timestamp from second assemble)
- `witnesses/bundle_manifest.sha256`

Executable members (engine, aevara_state file, cosmology, pyodide) are byte-identical. EXPO was not re-staged after step 8.

---

## G2-A.5.5 â€” Release parity: `frontend_wasm_matches_canonical`

### What the check actually requires

```text
frontend_wasm_sha == canonical_engine_sha
  AND canonical_engine_sha == freeze_lock.wasm_artifact_sha256
  AND canonical_engine_sha == aevara_state.lock.wasm_sha256
```

### Live measurements (post-failure tree)

| Artifact | SHA-256 prefix |
|----------|----------------|
| `dist/artifacts/wasm/engine.wasm` (canonical) | `25661bbcâ€¦` |
| `dist/artifacts/frontend/assets/wasm/engine.wasm` | `25661bbcâ€¦` |
| `contract/freeze/contract.freeze.lock.json` | `25661bbcâ€¦` |
| `contract/temporal/aevara_state.lock.json` | **`f65e7418â€¦`** |
| Unified / AstroApp `aevara_state.json` field `wasm_sha256` | **`f65e7418â€¦`** |
| Unified / AstroApp `wasmManifest.wasm_engine_sha256` | `25661bbcâ€¦` |

**Breakdown:**

| Clause | Result |
|--------|--------|
| frontend WASM bytes == canonical | **PASS** (not a byte/timestamp/filename issue) |
| canonical == freeze | **PASS** |
| canonical == aevara_state.lock | **FAIL** |

**Root cause:** Misleading check name. Frontend WASM **matches** canonical. Failure is the **stale `aevara_state` temporal lock** (and its mirrored JSON), still advertising the previous engine hash `f65e7418â€¦` after freeze + engine advanced to `25661bbcâ€¦`.

Not caused by: Metro hashed filename alone, mtime-only drift, or wrong frontend mirror path for `assets/wasm/engine.wasm`.

---

## G2-A.5.6 â€” Release parity: `manifests_aligned`

### Definition

```text
unified/wasmManifest.json.wasm_engine_sha256
  == aevara_state.lock.json.wasm_sha256
  == canonical engine_sha256
```

### Field-level comparison

| Field | Value |
|-------|-------|
| `dist/artifacts/unified/wasmManifest.json` â†’ `wasm_engine_sha256` | `25661bbcâ€¦` |
| `contract/temporal/aevara_state.lock.json` â†’ `wasm_sha256` | `f65e7418â€¦` |
| Canonical `engine_sha256` | `25661bbcâ€¦` |

**Why:** `stage_mobile_wasm` / UAEC refresh `wasmManifest` to the new engine hash; `write_aevara_state_lock()` is **not** invoked in the `build_project` chain when WASM is rebuilt. Freeze was updated (or already matched) for the new hash; aevara state lock was left at the prior certification (`certified_at: 2026-07-10T15:29:17+00:00` with `f65e7418â€¦`).

---

## G2-A.5.7 â€” One issue or two?

### Conclusion: **related, not identical**

```text
                    WASM rebuild advances engine hash
                         /                      \
                        /                        \
         aevara_state.lock NOT refreshed     stale desktop release.lock
                        \                        /
                         \                      /
              release parity FAIL          bind_witnesses copies lock
              (aevara conjunction)         AFTER digest write
                         \                      /
                          \                    /
                     build stops at         BUNDLE_IDENTITY_MISMATCH
                     assemble_release_lock   at runtime verify
```

| Claim | Evidence |
|-------|----------|
| **Not identical** | Parity fails on `aevara_state.wasm_sha256` vs engine; witness fails on whole-tree digest while calendar/cosmology/pyodide member hashes **pass** (including the aevara_state **file** hash vs manifest `file_shas`) |
| **Not causal chain Aâ†’B** | Parity failure does **not** produce the witness failure. Witness fails because of post-bind `release.lock.json` injection (+ `rebuild=False` witness include bug). Parity failure only prevents writing a *new* release.lock |
| **Related** | Both are orchestration/stale-artifact problems after WASM hash movement; both leave Runtime 1.0 checks correctly rejecting the build outputs |

Semantic note: inside the bundle, `aevara_state.json` **file** SHA matches the manifest, but the **JSON field** `wasm_sha256` still says `f65e7418â€¦` while `engine.wasm` bytes are `25661bbcâ€¦`. That semantic drift is what parity catches; tree-witness failure is a different mechanism.

---

## Answers for OBS-3G2-B (actionable, no fix applied here)

1. **Canonical artifact:** `dist/runtime_bundle/` â€” but it is re-assembled mid-build; treat post-frontend canonical as the live canonical for WEB.  
2. **Runtime executes:** shell staged copy â€” EXPO may be stale vs canonical; DESKTOP missing after Tauri stage.  
3. **Witness failure:** first stage `bundle_tree_witness` / `BUNDLE_IDENTITY_MISMATCH`.  
4. **Parity failure:** both flags fail because `aevara_state.lock.json#wasm_sha256` â‰  live engine/freeze/manifest.  
5. **Post-bind mutation:** `release.lock.json` copy after witness write â€” must be fixed or ordered before digest for identity to hold.  
6. **Do not blame RuntimeKernel / verifier** â€” member checks pass; identity check correctly detects tree drift.

### Suggested G2-B focus (investigation only â€” not implemented)

- Refresh or gate `aevara_state` lock when freeze/engine hash changes (parity).  
- Stop post-bind `release.lock` injection; include it in digest or bind after copy.  
- Fix witness path exclude (`witnesses/bundle_manifest.sha256`) on bind.  
- Re-stage all shells after final assemble; re-stage DESKTOP after Tauri `rmtree`.  
- Avoid or correctly handle `assemble_bundle(rebuild=False)` after a witnessed tree exists.

---

## Scope confirmation

- No Runtime ABI / Kernel / Bootstrap / Verifier / Certification code modified.  
- No build reordering or repairs applied.  
- Temporary probes deleted after evidence capture.
