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
# OBS-3G2-A.6 â€” Runtime Bundle State Transition Audit

**Phase:** OBS-3G2-A.6 (Investigation Only)  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Complete â€” documentation only  
**Date:** 2026-07-10  
**Depends on:** OBS-3G2-A.5 failure investigation  
**Constraint:** No code modifications; Scientific Runtime behavior unchanged

---

## 1. Runtime Bundle Assembly Timeline

Scope: every call reachable from a normal `poetry run python scripts/build_project.py` run, plus the standalone CLI. Values for â€œbefore/afterâ€ are **structural** (what the code does), not a live instrumented run.

### 1.1 Chronological table â€” `build_project.py` (full release build)

| # | Call | Caller | `rebuild` | Destination | Witness before | Witness after | `bundle_id` before | `bundle_id` after |
|---|------|--------|-----------|-------------|----------------|---------------|--------------------|-------------------|
| T1 | `assemble_bundle()` via `assemble_runtime_bundle()` | `scripts/build/build_project.py` L60 | **True** (default) | `dist/runtime_bundle/` | Absent (tree `rmtree`â€™d if existed) | `witnesses/bundle_manifest.sha256` written; optional `release.lock.json` copied **after** | n/a (tree wiped) | **New** â€” `sha256_tree` of pre-manifest tree, then `manifest.json` written |
| T2 | `assemble_bundle()` via `stage_all_shell_bundles(rebuild=False)` | `build_project.py` L61 â†’ `runtime_bundle.stage_all_shell_bundles` L398 | **False** | `dist/runtime_bundle/` (in place) | Prior T1 witness **still on disk** | Witness **rewritten**; may re-copy `release.lock.json` after | T1 id in old `manifest.json` | **New** â€” recomputed; always changes (see Â§2) |
| T3 | `stage_shell_bundle(EXPO)` | `stage_all_shell_bundles` L401 | n/a (copy) | `AstroApp/assets/runtime_bundle/` | Dest removed if present, then full `copytree` from canonical | Same as canonical **at T2** | n/a | Equals canonical after T2 |
| T4 | `stage_shell_bundle(WEB)` | `stage_all_shell_bundles` L402 | n/a | `dist/artifacts/frontend/assets/runtime_bundle/` | Dest removed + `copytree` | Same as canonical at T2 | n/a | Equals canonical after T2 |
| T5 | `stage_shell_bundle(DESKTOP)` | `stage_all_shell_bundles` L403 | n/a | `dist/artifacts/desktop/assets/runtime_bundle/` | Dest removed + `copytree` | Same as canonical at T2 | n/a | Equals canonical after T2 |
| T6 | *(implicit destroy)* Expo `export --output-dir dist/artifacts/frontend` | `build_static_frontend.py` L95â€“109 | n/a | Wipes/replaces frontend export tree | WEB runtime_bundle from T4 **gone** (observed) | Absent under frontend | T4 id lost with tree | n/a |
| T7 | `assemble_bundle(rebuild=False)` | `build_static_frontend.py` L157â€“158 | **False** | `dist/runtime_bundle/` | T2 witness present | Witness rewritten again; optional post-bind `release.lock` | T2 id | **New** again |
| T8 | `stage_shell_bundle(WEB)` | `build_static_frontend.py` L159 | n/a | `dist/artifacts/frontend/assets/runtime_bundle/` | Recreated from canonical after T7 | Matches canonical after T7 | n/a | Equals canonical after T7 |
| T9 | *(implicit destroy)* `stage_desktop_tauri_tree` `rmtree(out)` | `tauri_bundle.py` L200â€“201 via `build_tauri_release.py` | n/a | Entire `dist/artifacts/desktop/` | DESKTOP runtime_bundle from T5 **deleted** | Not restored by current pipeline | T5 id lost | n/a |
| T10 | `assemble_release_lock()` | `build_project.py` L97â€“103 | n/a | Writes `dist/artifacts/desktop/release.lock.json` + copy to frontend assets | Does **not** rebind runtime witnesses | If it succeeded, next assemble could copy lock into witnesses | n/a | n/a â€” currently fails parity (A.5) |

**Not called by `build_project` after T7:** `stage_shell_bundle(EXPO)`, `stage_shell_bundle(DESKTOP)`, `stage_all_shell_bundles`.

### 1.2 Standalone CLI â€” `scripts/build/assemble_runtime_bundle.py`

| Mode | Calls |
|------|--------|
| Default (no `--shell`) | `assemble_runtime_bundle(rebuild=not --no-rebuild)` then **`stage_all_shell_bundles(rebuild=False)`** â€” same double-assemble pattern as build_project |
| `--shell <name>` | One `assemble_bundle` + one `stage_shell_bundle` |
| `--parity-check` | After staging, `assert_shell_bundle_parity()` |

### 1.3 Call graph (production path)

```
build_project.py
  assemble_runtime_bundle()                    # T1 rebuild=True
  stage_all_shell_bundles(rebuild=False)       # T2 assemble False + T3â€“T5 stage
  build_static_frontend.py
    expo export                                # T6 destroys WEB stage
    â€¦ UAEC mirror â€¦
    assemble_bundle(rebuild=False)             # T7
    stage_shell_bundle(WEB)                    # T8
  build_tauri_release.py
    stage_desktop_tauri_tree()                 # T9 rmtree desktop
  assemble_release_lock()                      # T10 (parity gate)
```

---

## 2. Bundle Identity Lifetime

### 2.1 How `bundle_id` is generated

In `generate_manifest()` (`runtime_bundle.py`):

```text
bundle_id = sha256_tree(self.bundle_root)   # hash of ALL files currently on disk
timestamp = utc_now_iso()
â†’ write manifest.json (includes bundle_id + timestamp)
```

`sha256_tree`: sorted relative paths + file bytes (no mtimes). At computation time the **new** `manifest.json` is not yet written, so the hash includes the **previous** `manifest.json` if `rebuild=False`.

### 2.2 Lifecycle

| Event | Effect on `bundle_id` |
|-------|------------------------|
| First generation | End of each `assemble_bundle` â†’ `generate_manifest` |
| `rebuild=True` | Tree wiped â†’ id is hash of freshly copied members **before** new manifest write |
| `rebuild=False` | **Regenerates** every time; does not preserve prior id |
| Why it changes on rebuild=False | (1) new `timestamp` will be written but id is from **old** tree; (2) old witness / release.lock / recopied members alter tree hash; (3) any content drift |
| Shell staging | `copytree` â€” **preserves** whatever `manifest.json` (and thus `bundle_id`) canonical has **at copy time** |
| After shell staging | No step rewrites shell `manifest.json` in place except by **replacing the whole tree** (restage) or **deleting** it |

### 2.3 When identity becomes unstable

Identity is stable only for the interval:

```text
[bind_witnesses returns]  â†’  [next assemble_bundle OR destructive wipe]
```

In `build_project`, that interval is **broken immediately** by T2 (`stage_all_shell_bundles` re-assembles with `rebuild=False`), and again by T7 (frontend).

**Documented instability points:**

1. T1 â†’ T2: canonical id replaced before any consumer permanence  
2. T2 â†’ T7: EXPO/DESKTOP still hold T2 id; canonical moves to T7 id; WEB restaged to T7  
3. T5 â†’ T9: DESKTOP copy destroyed  
4. T4 â†’ T6: WEB copy destroyed  

---

## 3. Witness Binding Audit

### 3.1 `bind_witnesses()` inputs

| Aspect | Behavior |
|--------|----------|
| **Explicit first entry** | `( "manifest.json", manifest_bytes )` always prepended |
| **Walk** | All files under `bundle_root` via `_iter_bundle_files()` â†’ `rglob`, then **`sorted(Path)`** |
| **Per file** | `( rel_posix, file_bytes )` appended |
| **Exclusion rule** | Skip only if `rel == "bundle_manifest.sha256"` (`BUNDLE_WITNESS_NAME`) |
| **Actual witness path** | `witnesses/bundle_manifest.sha256` â€” **does not match** exclusion string |
| **Ordering** | Manifest pair first; then sorted absolute `Path` order of all files (includes `manifest.json` **again**) |
| **Algorithm** | `sha256( concat( rel_utf8 + 0x00 + content + 0x00 for each pair ) )` via `sha256_bytes` |

### 3.2 Outputs

| Output | Path | When written |
|--------|------|--------------|
| Bundle tree witness | `witnesses/bundle_manifest.sha256` | After digest computed |
| Optional release lock copy | `witnesses/release.lock.json` | **After** witness file write, if `dist/artifacts/desktop/release.lock.json` exists |
| Other witness dir members (not produced by bind) | `uaec_manifest.json`, cosmology provenance (copied during assemble) | During `assemble_bundle` body, **before** `generate_manifest` / `bind_witnesses` |

### 3.3 Files written **after** `bundle_manifest.sha256`

| # | File | Condition |
|---|------|-----------|
| 1 | `witnesses/release.lock.json` | Iff `ARTIFACT_DESKTOP / "release.lock.json"` exists at bind time |

**No other writes** occur inside `bind_witnesses` after the witness digest file.

**However:** any later `assemble_bundle` rewrites `manifest.json`, rebinds the witness, and may copy `release.lock` again. Shell `copytree` / `rmtree` are outside `bind_witnesses` but mutate staged trees.

### 3.4 Verifier vs builder (consistency surface)

| | Builder (`bind_witnesses`) | Verifier (`RuntimeBundleVerifier.ts`) |
|--|---------------------------|----------------------------------------|
| Exclude | `"bundle_manifest.sha256"` only | `"bundle_manifest.sha256"` **and** `"witnesses/bundle_manifest.sha256"` |
| Manifest | Double-counted (explicit + walk) | Double-counted (explicit + walk) |
| `release.lock.json` | Included in digest if present **during** walk; may be **added after** digest | Included if present at verify time |

---

## 4. Witness Path Consistency â€” Proof

### 4.1 Constants

```text
BUNDLE_WITNESS_NAME = "bundle_manifest.sha256"          # builder exclude needle
On-disk relative path = "witnesses/bundle_manifest.sha256"
```

### 4.2 Exclusion check (builder)

```python
rel = path.relative_to(self.bundle_root).as_posix()
if rel == BUNDLE_WITNESS_NAME:  # "bundle_manifest.sha256"
    continue
```

`"witnesses/bundle_manifest.sha256" == "bundle_manifest.sha256"` â†’ **False**.

### 4.3 Does `rebuild=False` hash the previous witness?

**Yes.** Proof by control flow:

1. `rebuild=False` â†’ **no** `rmtree`  
2. Prior `witnesses/bundle_manifest.sha256` remains  
3. `_iter_bundle_files()` yields that path  
4. Exclusion does not skip it  
5. Prior witness **bytes are mixed into the new digest**  
6. New digest is then written **over** that same path  
7. TS verifier **excludes** `witnesses/bundle_manifest.sha256` when recomputing  

Therefore recorded digest â‰  verifier digest whenever a previous witness existed at bind time.

### 4.4 Interaction with `build_project` double-assemble

Even a clean tree:

1. T1 `rebuild=True`: no prior witness during digest â†’ bind can be self-consistent **if** no post-bind `release.lock`  
2. T2 `rebuild=False`: **hashes T1 witness into T2 digest** â†’ identity broken for Runtime verification  

This is a **code-path certainty**, not a hypothesis.

---

## 5. Shell Synchronization Audit

### 5.1 Expo â€” `AstroApp/assets/runtime_bundle/`

| Phase | Step | Effect |
|-------|------|--------|
| Initial | T3 `stage_shell_bundle(EXPO)` | Full replace from canonical (post-T2) |
| Later assemble T7 | â€” | **Not restaged** |
| Final after `build_project` | Last touch: **T3** | Holds **T2-era** `manifest.json` / witness; member files may still match T7 if UAEC inputs unchanged (A.5: only manifest+witness differed) |

### 5.2 Web â€” `dist/artifacts/frontend/assets/runtime_bundle/`

| Phase | Step | Effect |
|-------|------|--------|
| Initial | T4 stage | = canonical T2 |
| Expo export T6 | export to `dist/artifacts/frontend` | **Removed** (observed) |
| `_stage_wasm_in_export` | sync `engine*.wasm` under export | runtime_bundle **absent** â†’ no touch |
| UAEC mirror | legacy `assets/wasm`, manifests, cosmology zip | Does **not** write `assets/runtime_bundle/` |
| T7â€“T8 | reassemble + stage WEB | **Last touch** â€” matches canonical T7 |
| `build_project` post-frontend UAEC mirror | again legacy only | No runtime_bundle change |
| Final | Last touch: **T8** | = canonical after T7 |

### 5.3 Desktop â€” `dist/artifacts/desktop/assets/runtime_bundle/`

| Phase | Step | Effect |
|-------|------|--------|
| Initial | T5 stage | = canonical T2 |
| Tauri stage T9 | `rmtree(dist/artifacts/desktop)` | **Deleted** |
| UAEC `mirror_unified_to_desktop` | restores legacy assets under desktop | **Does not** restore `assets/runtime_bundle/` |
| Final | **Absent** | No runtime_bundle after successful Tauri staging |

### 5.4 Last-touch summary

| Shell tree | Last writer in full build |
|------------|---------------------------|
| Canonical `dist/runtime_bundle/` | T7 `assemble_bundle(rebuild=False)` in `build_static_frontend` |
| Expo | T3 (early `stage_all_shell_bundles`) |
| Web | T8 (`stage_shell_bundle(WEB)` in frontend build) |
| Desktop | **None surviving** â€” last successful stage was T5, then deleted at T9 |

---

## 6. Desktop Deletion Audit

### 6.1 Exact `rmtree`

```python
# scripts/build/tauri_bundle.py â€” stage_desktop_tauri_tree()
out = (output_dir or desktop_tauri_output_dir()).resolve()  # ARTIFACT_DESKTOP
if out.exists():
    shutil.rmtree(out)   # â† deletes ENTIRE dist/artifacts/desktop/
out.mkdir(parents=True)
```

Default `out` = `dist/artifacts/desktop/` (`ARTIFACT_DESKTOP`).

### 6.2 What is removed

Everything under `dist/artifacts/desktop/`, including:

- `assets/runtime_bundle/` (T5 stage)
- Prior `release.lock.json` at desktop root (if any)
- Prior `frontend/dist/`, `tauri/`, etc.

### 6.3 What is recreated

| Recreated | By |
|-----------|-----|
| `tauri/OraeAevara[.exe]` | copy of cargo binary |
| `frontend/dist/` | copy of `ARTIFACT_FRONTEND` |
| `assets/engine.wasm`, `wasmManifest.json`, `aevara_state.json`, `artifact_pack.json`, `uaec_manifest.json` | `mirror_unified_to_desktop` |
| Nested `frontend/dist/assets/â€¦` UAEC mirrors | same |
| `OFFLINE_ONLY.flag` | written by stager |

### 6.4 What is **not** restored

| Missing after T9 | Notes |
|------------------|-------|
| `assets/runtime_bundle/` | **Not** restaged |
| `release.lock.json` | Written only later by `assemble_release_lock` (currently fails) |

**A.5 claim verified:** `stage_desktop_tauri_tree()` removes runtime_bundle via full-tree `rmtree`.

---

## 7. Frontend Runtime Evolution

Trace of `dist/artifacts/frontend/assets/runtime_bundle/`:

```
T4  present (= canonical T2)
        â”‚
T6  Expo export --output-dir frontend
        â”‚  â†’ tree replaced; runtime_bundle absent (observed)
        â–¼
    _stage_wasm_in_export
        â”‚  â†’ rglob engine*.wasm; no runtime_bundle yet
        â–¼
    UAEC mirror_unified_to_frontend_assets
        â”‚  â†’ legacy assets only; still no runtime_bundle
        â–¼
T7  assemble_bundle(rebuild=False) on CANONICAL only
        â”‚  â†’ frontend still without runtime_bundle
        â–¼
T8  stage_shell_bundle(WEB)
        â”‚  â†’ frontend runtime_bundle = canonical T7
        â–¼
    write_fpr (provenance beside export; not inside runtime_bundle)
        â–¼
    build_project mirror_unified_to_frontend_assets again
        â”‚  â†’ legacy only
        â–¼
FINAL  web == canonical (T7); expo still T2; desktop missing
```

### When frontend diverges from canonical

| Window | Diverged? |
|--------|-----------|
| After T4, before T6 | No (copy of T2) |
| T6 â†’ T8 | Yes â€” **missing** while canonical still exists (then T7 mutates canonical alone) |
| After T8 | No â€” restaged from post-T7 canonical |
| vs Expo | Yes â€” Expo never receives T7 |

---

## 8. `aevara_state.lock` Ownership

### 8.1 Identity

| Path | Role |
|------|------|
| `contract/temporal/aevara_state.lock.json` | Authoritative temporal lock |
| `AstroApp/assets/aevara_state.json` | Mirror written atomically with the lock |

### 8.2 Who writes / updates

| Writer | When |
|--------|------|
| `buildlib.aevara_state.write_aevara_state_lock()` | Called from `scripts/build/build_wasm_engine.py` after registering WASM hash; also `scripts/dev/generate_aevara_state.py` |

### 8.3 Who consumes

| Consumer | Use |
|----------|-----|
| `build_aevara_state` / `verify_aevara_state` | Build & verify lock fields from freeze + constants |
| UAEC `source_paths()` | Copies `AstroApp/assets/aevara_state.json` into unified |
| Runtime Bundle calendar package | Copies unified â†’ `engines/calendar/aevara_state.json` |
| `release_lock._compute_parity` / `_collect_wasm_section` | Compares `load_aevara_state_lock()["wasm_sha256"]` to canonical engine |
| `contract_freeze` (references lock path) | Integrity snapshot coupling |

### 8.4 When it SHOULD change

When any of these change in a certified way:

- `wasm_sha256` (engine artifact)  
- contract / calendar / cosmology identity fields derived in `build_aevara_state`  
- e2e temporal vector hash  

Expected pipeline after new `engine.wasm`: **refresh lock so `wasm_sha256` equals live engine and freeze.**

### 8.5 When it DOES change â€” and the ordering bug

`build_wasm_engine.build()` order today:

```text
1. write engine.wasm
2. _update_engine_version_hash(digest)     # engine_version.py â† new hash
3. write_aevara_state_lock()              # reads FREEZE lock for wasm_sha256 FIRST
4. write_freeze_lock()                    # freeze â† new hash AFTER aevara write
```

`build_aevara_state()` prefers:

```text
wasm_sha = freeze["wasm_artifact_sha256"] or engine_version_registered
```

So on a normal WASM rebuild, aevara lock is written from the **previous** freeze hash, then freeze advances. **This is the mechanical cause of A.5â€™s `f65e7418â€¦` vs `25661bbcâ€¦` split.**

### 8.6 Expected vs actual on engine hash change

| Step | Expected | Actual |
|------|----------|--------|
| Freeze updated to new engine | Yes | Yes (step 4) |
| aevara lock updated to new engine | Yes | **No** â€” written in step 3 from old freeze |
| UAEC / bundle carry aevara JSON | Mirror of lock/mobile state | Carries stale `wasm_sha256` field |

---

## 9. Release Lock Ownership

### 9.1 Paths

| Path | Classification |
|------|----------------|
| `dist/artifacts/desktop/release.lock.json` | Primary write target of `assemble_release_lock` |
| `dist/artifacts/frontend/assets/release.lock.json` | Copy from desktop assemble |
| `*/runtime_bundle/witnesses/release.lock.json` | Optional copy inside Runtime Bundle witnesses |

### 9.2 Who writes

| Writer | Output |
|--------|--------|
| `buildlib.release_lock.assemble_release_lock()` | Desktop primary + frontend assets copy |
| `RuntimeBundleBuilder.bind_witnesses()` | Copies desktop â†’ `witnesses/release.lock.json` if desktop file exists |

### 9.3 Who consumes

| Consumer | Path used |
|----------|-----------|
| `assert_release_lock` / launch validation | Desktop / packaged lock |
| `resolveEngineArtifacts.ts` (web release mode) | `/assets/release.lock.json` (frontend assets â€” **not** necessarily bundle witnesses) |
| `ResolvedRuntimeBundle.resolveWitnessPaths` | Exposes optional `release_lock` under witnesses |
| `RuntimeBundleVerifier` | Does **not** specially validate release.lock; if present it affects **tree digest** only |

### 9.4 Why copied into witnesses?

Source comment: *â€œOptional release.lock copy when present from desktop build.â€*  
It is treated as an optional witness artifact colocated with the bundle, not as an input to member-hash checks.

### 9.5 Should Runtime identity logically depend on it?

**Documentation only (no recommendation):**

- **Today (de facto):** Yes, if the file is present at verify time â€” it is part of the whole-tree witness digest; and if copied **after** bind, it breaks identity.  
- **Semantic role elsewhere:** Release parity / web artifact resolution (`resolveEngineArtifacts`), not RuntimeKernel execution.  
- **Architectural tension:** Release lock is produced **after** desktop staging and depends on FPR/TER/parity; Runtime Bundle is assembled **before** that. Copying a **previous** buildâ€™s lock into a **new** bundle couples unrelated epochs.

---

## 10. Canonical Runtime Definition

### 10.1 Single canonical object

**Canonical:** `dist/runtime_bundle/`  
Producer: `RuntimeBundleBuilder.assemble_bundle`  
Authority: Runtime Artifact Specification / OBS-3C

### 10.2 Classification of runtime-related directories

| Path | Class |
|------|--------|
| `dist/runtime_bundle/` | **canonical** |
| `AstroApp/assets/runtime_bundle/` | **derived** (shell stage â€” Expo) |
| `dist/artifacts/frontend/assets/runtime_bundle/` | **derived** (shell stage â€” Web) |
| `dist/artifacts/desktop/assets/runtime_bundle/` | **derived** (shell stage â€” Desktop; often **temporary**/absent post-Tauri) |
| `dist/artifacts/wasm/engine.wasm` | **canonical** (WASM bytes only â€” not the Runtime Bundle) |
| `dist/artifacts/unified/` | **canonical** for UAEC; **input** to Runtime Bundle |
| `dist/artifacts/pyodide/cosmology_bundle.zip` | **canonical** cosmology package input |
| `AstroApp/assets/wasm/` | **compatibility** (legacy Metro/UAEC) |
| `AstroApp/assets/wasmManifest.json`, `aevara_state.json` | **compatibility** / UAEC sources (aevara also lock mirror) |
| `dist/artifacts/frontend/assets/wasm/` | **mirror** (UAEC + sync) |
| `dist/artifacts/frontend/assets/assets/wasm/engine.*.wasm` | **temporary**/build product (Expo content-hash naming) |
| `dist/artifacts/desktop/assets/*` (non-runtime_bundle) | **mirror** (UAEC) |
| `contract/freeze/contract.freeze.lock.json` | **canonical** contract freeze |
| `contract/temporal/aevara_state.lock.json` | **canonical** temporal lock |
| `dist/artifacts/desktop/release.lock.json` | **canonical** for release parity record (when present) |
| `dist/artifacts/frontend/assets/release.lock.json` | **mirror** of release lock |
| `runtime_bundle/witnesses/release.lock.json` | **derived**/optional; epoch-coupling risk |
| `dist/runtime_certification/` | **derived** certification registry output |
| `frontend/dist` (compat junction) | **obsolete**/compat view (`dist_layout.COMPAT_*`) |

---

## 11. Build Graph (annotated mutations)

```
build_wasm_engine
  â€¢ write dist/artifacts/wasm/engine.wasm
  â€¢ update engine_version.py hash
  â€¢ write aevara_state.lock (+ AstroApp aevara_state.json)  âš  from OLD freeze
  â€¢ write freeze.lock                                        â† NEW engine hash
        â”‚
        â–¼
stage_mobile_wasm
  â€¢ AstroApp/assets/wasm/engine.wasm + wasmManifest         (compat)
        â”‚
        â–¼
build_cosmology_bundle â†’ dist/artifacts/pyodide/
        â”‚
        â–¼
UAEC assemble_unified_bundle
  â€¢ dist/artifacts/unified/ from wasm + AstroApp sources
mirror_unified_to_expo                                      (compat mirrors)
        â”‚
        â–¼
Runtime Bundle
  T1 assemble rebuild=True     â†’ dist/runtime_bundle/  [MUTATE: create/wipe]
  T2 assemble rebuild=False    â†’ same                  [MUTATE: rebind; âš  prior witness hashed]
  T3â€“T5 stage EXPO/WEB/DESKTOP [MUTATE: replace shell trees]
        â”‚
        â–¼
Frontend (build_static_frontend)
  T6 expo export               â†’ dist/artifacts/frontend/  [MUTATE: wipe WEB runtime_bundle]
  _stage_wasm_in_export        â†’ engine*.wasm sync         [MUTATE: legacy/hashed wasm]
  UAEC mirror frontend         â†’ legacy assets             [MUTATE]
  T7 assemble rebuild=False    â†’ canonical                 [MUTATE: new bundle_id/witness]
  T8 stage WEB                 â†’ frontend runtime_bundle   [MUTATE: restore derived]
  write_fpr                    â†’ .orae-frontend-provenance [MUTATE: beside export]
        â”‚
        â–¼
build_project UAEC mirror frontend again                   [MUTATE: legacy only]
        â”‚
        â–¼
Desktop (build_tauri_release)
  T9 rmtree dist/artifacts/desktop/                        [MUTATE: delete DESKTOP runtime_bundle]
  recreate tauri + frontend/dist + UAEC assets             [MUTATE: no runtime_bundle]
  build_project UAEC mirror desktop                        [MUTATE: legacy only]
        â”‚
        â–¼
Certification / release gate
  assemble_release_lock        â†’ desktop + frontend lock   [MUTATE or FAIL parity]
  validate_uaec / artifacts    â†’ checks                    [read]
  npm run certify-runtime      â†’ NOT wired into build_project (OBS-3G1/G2-C)
```

---

## Confirmed facts

1. **Canonical Runtime Bundle** is `dist/runtime_bundle/`.  
2. **Every full `build_project` performs â‰¥3 assembles:** T1 True, T2 False, T7 False.  
3. **`stage_all_shell_bundles(rebuild=False)` always re-assembles** before staging â€” it is not stage-only.  
4. **`rebuild=False` regenerates `bundle_id`** and rebinds witnesses.  
5. **Builder excludes `bundle_manifest.sha256` but the file lives at `witnesses/bundle_manifest.sha256`** â€” prior witness is hashed on non-wipe binds.  
6. **Exactly one post-witness write in `bind_witnesses`:** optional `release.lock.json` copy.  
7. **Expo shell is not restaged after T7**; Web is; Desktop is deleted by Tauri `rmtree` and not restored.  
8. **`write_aevara_state_lock` runs before `write_freeze_lock`** in `build_wasm_engine`, so aevara `wasm_sha256` lags the new engine/freeze.  
9. **Release lock is not required for RuntimeKernel**, but if present under witnesses it participates in tree identity.  
10. **Runtime 1.0 verifier correctly rejects** trees after T2/T7 under current bind rules (A.5).  

---

## Remaining unknowns

1. **Exact Expo export deletion semantics** (full directory clear vs overwrite-only) â€” only effects observed; not Expoâ€™s internal algorithm.  
2. **Whether `synchronize_wasm_copies_under` has ever rewritten** `runtime_bundle/.../engine.wasm` in a build where WEB stage survived until `_stage_wasm_in_export` (ordering usually prevents this).  
3. **Historical intent** of copying `release.lock` into bundle witnesses (comment only; no design doc cited in-tree beyond optional copy).  
4. **Whether any packaged desktop layout** re-injects `assets/runtime_bundle` outside `build_project` (installers archived).  
5. **Byte-level sort-order parity** between Python `sorted(Path)` and TS `localeCompare` on Windows paths â€” both double-count manifest; residual platform sort drift not exhaustively proven for all trees.

---

## Questions requiring architectural decisions (for G2-B+)

1. **Single assemble point:** Should `build_project` assemble the Runtime Bundle **once**, after all inputs (including refreshed aevara/freeze) are final?  
2. **Stage-only API:** Should `stage_all_shell_bundles` stop calling `assemble_bundle`?  
3. **Witness exclude path:** Align builder with verifier (`witnesses/bundle_manifest.sha256`) â€” decision is build-layer, must not change digest semantics accidentally for already-shipped bundles.  
4. **`release.lock` in witnesses:** Include-before-bind, exclude-from-identity, or stop copying?  
5. **Desktop restage:** Must `stage_shell_bundle(DESKTOP)` run **after** `stage_desktop_tauri_tree`?  
6. **Expo restage:** Must EXPO be refreshed after final canonical assemble?  
7. **aevara/freeze order:** Freeze-then-aevara vs aevara-from-`engine_version` digest directly?  
8. **Does Runtime identity depend on release lock?** Product/architecture choice â€” affects whether certification and Runtime Bundle are one artifact or two layers.

---

## Recommended implementation order for OBS-3G2-B

Order chosen to remove **identity corruption** before **orchestration polish**, without requiring Runtime ABI changes:

1. **Fix aevara/freeze write order** in `build_wasm_engine` (or write aevara after freeze) so lock `wasm_sha256` matches live engine â€” unblocks release parity.  
2. **Fix witness exclusion** to skip `witnesses/bundle_manifest.sha256` (match verifier).  
3. **Eliminate post-bind `release.lock` mutation** (copy before digest, or stop copying, or exclude from identity â€” pick one decision from Â§Questions).  
4. **Remove double-assemble:** `assemble_runtime_bundle` once; make `stage_all_shell_bundles` stage-only.  
5. **Final assemble after final inputs**, then stage **all** shells (EXPO, WEB, DESKTOP).  
6. **Restage DESKTOP after** `stage_desktop_tauri_tree` (and WEB after frontend export â€” already partially done).  
7. **Only then** consider release.lock epoch coupling and certify-runtime wiring (G2-C).

Do **not** start with certify integration or UAEC retirement â€” those amplify broken identity.

---

## End report

| Item | Result |
|------|--------|
| **Files created** | `docs/development/OBS_3G2_A6_RUNTIME_STATE_AUDIT.md` |
| **Files modified** | **None** |
| **Provenance chain preserved** | Yes â€” audit is read-only; no artifact regeneration |
| **Scientific Runtime** | Untouched (no TS/Python Runtime behavior changes) |

### Remaining work before OBS-3G2-B implementation

- Resolve architectural questions 1â€“8 (especially release.lock identity + single assemble point).  
- Implement G2-B in the order above.  
- Re-run A.5 validation commands after G2-B: `build_project`, launcher validate, witness verify / certify-runtime.  
- Keep G2-C (certify integration) and G2-D (docs cleanup) sequenced after identity is stable.
