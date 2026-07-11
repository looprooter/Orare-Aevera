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
# OBS-3G2 â€” Runtime Bundle Architecture Audit

**Phase:** OBS-3G2 Audit (Phase 1)  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Audit only â€” no fixes applied  
**Date:** 2026-07-10  
**Symptom:** Packaged desktop fails at Runtime bootstrap with:

```
Failed to fetch dynamically imported module:
http://tauri.localhost/assets/runtime_bundle/engines/cosmology/pyodide/pyodide.asm.js
```

while Runtime Certification, launcher validate, FS verification, and FSâ†”URL equivalence all PASS.

---

## Verdict

**Root cause:** The staged Pyodide tree does not implement the official Pyodide `indexURL` file contract that the staged `pyodide.js` loader requires at runtime.

- Bootstrap constructs the **correct** URL.
- Tauri embeds the **staged** Runtime Bundle under `/assets/runtime_bundle/`.
- `pyodide.asm.js` is **not present** in any certified or packaged tree (never staged).
- Certification PASSes because it verifies the **staged provenance layout**, not Pyodideâ€™s runtime fetch contract.

This is a **missing asset / staging-layout mismatch**, not a Tauri path bug, not a BundleTransport bug, and not a G2-C certification false positive in the sense of â€œwrong verifierâ€ â€” the verifier is checking a layout that cannot boot in the browser.

---

## Files inspected

| Area | Paths |
|------|--------|
| Failure evidence | Terminal build log (`BUILD_PROJECT_OK`, certification PASS, launcher PASS) |
| Pyodide staging | `buildlib/pyodide_runtime.py` |
| Bundle assembly | `buildlib/runtime_bundle.py` |
| Staged trees | `dist/runtime_bundle/.../pyodide/`, expo/web/desktop mirrors, `dist/artifacts/frontend/assets/runtime_bundle/...` |
| npm Pyodide package | `AstroApp/node_modules/pyodide/` (`pyodide.asm.js` present, ~1.2MB) |
| Staged loader | `.../pyodide/pyodide.js` (requests `pyodide.asm.js`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json`) |
| Web loader | `wasm/pyodide_bridge/platform/loadPyodide.web.ts` |
| Node shim | `wasm/pyodide_bridge/platform/loadPyodide.node.ts` (`ensureNodeBundleIndexLayout`) |
| Package handles | `wasm/pyodide_bridge/runtimePackage.ts` |
| Bootstrap URL | `AstroApp/src/runtime/bootstrap/ResolvedRuntimeBundle.ts` (`resolveDesktopBundleRoot`) |
| Tauri embed | `tauri/src-tauri/tauri.conf.json` (`frontendDist` â†’ `dist/artifacts/frontend`) |
| Spec / history | `docs/runtime/RUNTIME_DISTRIBUTION_SPECIFICATION.md`, OBS-3DC2 / B.6.1 / B.6.2 reports |

---

## Pipeline diagram â€” where failure occurs

```
assemble Runtime Bundle
  stage_pyodide_runtime()
    copy pyodide.js
    copy pyodide.asm.wasm  â†’  RENAME to pyodide.wasm     â† layout diverges
    extract python_stdlib.zip â†’ stdlib/  (zip discarded) â† layout diverges
    wheels/pyodide-lock.json only                        â† layout diverges
    provenance records staged names only
    âœ— does NOT stage pyodide.asm.js                      â† ROOT GAP
        â†“
witness bind + shell stage (byte-identical copies of incomplete index)
        â†“
frontend export â†’ assets/runtime_bundle/ (same incomplete tree)
        â†“
Tauri build embeds frontendDist (same incomplete tree)
        â†“
release.lock â†’ Runtime Certification PASS
  (verifies staged files â‰¡ provenance; does not execute loadPyodide)
        â†“
launcher validate PASS (same integrity path)
        â†“
packaged exe boots
  resolveDesktopBundleRoot â†’ /assets/runtime_bundle
  loadPyodide.web.ts â†’ script src = indexURL + "pyodide.js"  âœ“ loads
  pyodide.js â†’ dynamic import(indexURL + "pyodide.asm.js")
        â†“
â˜…â˜… FAILURE: asset missing at packaged URL â˜…â˜…
```

Stages that are **architecturally correct** for what they claim:

| Stage | Status |
|-------|--------|
| Witness binding | OK for staged bytes |
| Shell staging / parity | OK |
| BundleTransport / FSâ†”URL | OK for staged inventory |
| RuntimeBundleCertification | OK for staged inventory |
| Launcher validation | OK (same verifier) |
| Frontend export of `runtime_bundle` | Present under `assets/runtime_bundle` |
| Tauri embedding | Embeds frontend dist including staged bundle |
| Bootstrap URL construction | Correct: `â€¦/pyodide/pyodide.asm.js` under `/assets/runtime_bundle/` |

Stage that is **wrong relative to browser Pyodide**:

| Stage | Status |
|-------|--------|
| `stage_pyodide_runtime` index layout | Incomplete / renamed vs official `indexURL` contract |

---

## Answers to audit questions

### Does the packaged application contain the entire Runtime Bundle?

It contains the **entire staged** Runtime Bundle (as certified). That staged tree is **not** a complete Pyodide `indexURL` directory.

### Is `pyodide.asm.js` physically present in the packaged assets?

**No.** Confirmed absent in:

- `dist/runtime_bundle/engines/cosmology/pyodide/`
- expo / web / desktop staged copies
- `dist/artifacts/frontend/assets/runtime_bundle/.../pyodide/`

Present only in `AstroApp/node_modules/pyodide/pyodide.asm.js` (build/dev dependency, not packaged).

### Does RuntimeBootstrap construct the correct URL for packaged assets?

**Yes.** Desktop root resolves to `/assets/runtime_bundle` (absolute URL under `tauri.localhost`). Cosmology `pyodide_index_dir` points at `â€¦/engines/cosmology/pyodide`. The failing URL matches that contract.

### Does the Tauri asset manifest expose the Runtime Bundle where Bootstrap expects it?

**Yes.** `frontendDist` = `../../dist/artifacts/frontend`. Export includes `assets/runtime_bundle/`. WebView serves it at `/assets/runtime_bundle/â€¦`.

### Mismatch between certified filesystem layout and packaged URL layout?

**No path mismatch.** Certified FS layout and packaged URL layout are the same incomplete tree. Equivalence tests correctly prove FS â‰¡ URL for **that** tree.

### Failure classification

| Candidate | Verdict |
|-----------|---------|
| Missing asset | **Primary** â€” `pyodide.asm.js` never staged |
| Incorrect asset path | No â€” path is correct for missing file |
| Bundler exclusion | No â€” file never entered the export tree |
| Dynamic import resolution | Symptom only â€” import target 404 |
| Packaging configuration | No â€” Tauri embeds what frontend export has |
| Architectural mismatch | **Yes** â€” staged â€œlogicalâ€ layout â‰  Pyodide `indexURL` layout |

---

## Evidence

### 1. Staged CORE_FILES rename / omit (authoritative staging)

```22:26:buildlib/pyodide_runtime.py
# Files staged into engines/cosmology/pyodide/ for browser bootstrap.
CORE_FILES = (
    ("pyodide.js", "pyodide.js"),
    ("pyodide.asm.wasm", "pyodide.wasm"),
)
```

`pyodide.asm.js` is not in `CORE_FILES`. Stdlib zip is extracted and removed; lockfile goes under `wheels/`.

### 2. Staged `pyodide.js` still requests official names

From staged `pyodide.js` (v0.27.7):

- `` `${indexURL}pyodide.asm.js` `` via dynamic `import`
- `` `pyodide.asm.wasm` `` via `instantiateWasm` / `locateFile`
- `` `python_stdlib.zip` `` default stdlib
- `` `pyodide-lock.json` `` at index root

### 3. npm package has the missing file; staged tree does not

| File | npm `pyodide` | Staged / packaged |
|------|---------------|-------------------|
| `pyodide.asm.js` | Yes (~1.2MB) | **No** |
| `pyodide.asm.wasm` | Yes | **No** (bytes present as `pyodide.wasm`) |
| `python_stdlib.zip` | Yes | **No** (extracted to `stdlib/`) |
| `pyodide-lock.json` (index root) | Yes | **No** (only `wheels/pyodide-lock.json`) |

`sha256(npm pyodide.asm.wasm) == sha256(staged pyodide.wasm)` â€” rename only.

### 4. Node already knows; web does not

`ensureNodeBundleIndexLayout` in `loadPyodide.node.ts` copies `pyodide.asm.js`, `pyodide-lock.json`, `python_stdlib.zip` and aliases `pyodide.wasm` â†’ `pyodide.asm.wasm` **at Node runtime** from `node_modules`.  

`loadPyodide.web.ts` has **no** equivalent â€” it only sets `indexURL` to the staged directory. Packaged desktop uses the web loader.

### 5. Why certification / launcher / equivalence PASS

They verify witness + provenance over the **staged** file set. They do not assert that `loadPyodide({ indexURL })` can resolve its required members. OBS-3G2-B.6.2 even treats leftover `pyodide.asm.*` / `python_stdlib.zip` / root `pyodide-lock.json` as **untracked** if present without provenance â€” reinforcing the incomplete layout.

### 6. Spec documents the divergent layout

`RUNTIME_DISTRIBUTION_SPECIFICATION.md` Â§5 explicitly specifies rename + extract. That distribution shape conflicts with upstream Pyodideâ€™s browser index contract once OBS-3DC2 switched web loading to bundle `indexURL`.

---

## Architectural drift (G2-B / G2-C)

| Item | Drift? |
|------|--------|
| G2-C build certification | No false architecture â€” correctly certifies staged bytes |
| G2-B.6 transport / URL inventory | No bug â€” inventory matches staged provenance |
| G2-B.6.2 â€œuntracked leftoversâ€ guard | **Amplifies** the gap by rejecting the files the browser loader needs unless provenance is updated |
| Pre-G2 staging (`pyodide_runtime.py` + distribution spec) | **Origin** of layout divergence |
| OBS-3DC2 Node shim | **Acknowledges** mismatch for Node only; web left broken for packaged offline boot |

Runtime 1.0 bootstrap / transport / certification **architecture** remains intact. The defect is **Pyodide staging content vs loader contract**, exposed when packaged desktop stopped using CDN and started using bundle `indexURL`.

---

## Recommended minimal correction(s) â€” Phase 2 only

Do **not** redesign Bootstrap, BundleTransport, or certification semantics.

1. **Align `stage_pyodide_runtime` with the official Pyodide index layout** consumed by staged `pyodide.js` / `loadPyodide({ indexURL })`:
   - Stage `pyodide.asm.js`
   - Stage `pyodide.asm.wasm` under that name (keep or dual-publish `pyodide.wasm` only if other handles still require it)
   - Stage `python_stdlib.zip` at index root (retain extracted `stdlib/` only if something still needs it)
   - Stage `pyodide-lock.json` at index root (wheels copy optional)
2. **Update `pyodide_runtime_provenance.json`** to list those files; keep the B.6.2 no-untracked-files invariant.
3. **Rebind Runtime Bundle witnesses** after the tree changes (required; identity will change because members change â€” science of calendar/cosmology packages unchanged if those bytes are untouched).
4. **Restage all shells**; re-run certification.
5. **Optional cleanup:** remove or narrow `ensureNodeBundleIndexLayout` once staging is sufficient (avoid Node-only mutation of trees).
6. **Optional gate:** static check (or cold `loadPyodide` smoke) that required index members exist under `pyodide_index_dir` â€” closes the â€œcert PASS / boot FAILâ€ gap without changing witness algorithms.

Out of scope for a minimal fix: bootstrap redesign, transport redesign, certification algorithm changes, scientific rebinding of calendar/cosmology artifacts beyond witness update for new pyodide members.

---

## Runtime 1.0 architecture intact?

**Yes**, with one distribution defect:

- Witness algorithm, BundleTransport, RuntimeBootstrap URL resolution, and certification path are sound for their contracts.
- Packaged failure is explained entirely by **incomplete Pyodide index staging** relative to upstream loader expectations.

---

## May OBS-3G2-D proceed?

**Not yet.** Complete Phase 2 (staging layout fix + rebind/restage) and Phase 3 (full release cycle through packaged cosmology load) first. Then OBS-3G2-D (docs / UAEC retirement) may proceed.

---

## Proposed roadmap (confirmed)

| Phase | Action |
|-------|--------|
| **1 â€” Audit (this document)** | Complete |
| **2 â€” Apply fixes** | Staging/provenance alignment only; no feature work |
| **3 â€” E2E validation** | `preflight` â†’ `build_project` â†’ certify â†’ launcher validate â†’ packaged exe â†’ cosmology load |
| **4 â€” OBS-3G2-D** | Docs / retirement after Phase 3 green |
