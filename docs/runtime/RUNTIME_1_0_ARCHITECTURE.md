# Runtime 1.0 — Architecture

**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Frozen (OBS-3G2 Phase 6)  
**Companion:** [`RUNTIME_1_0_FREEZE.md`](./RUNTIME_1_0_FREEZE.md)

This document is the permanent architectural reference for Runtime 1.0.  
Implementation modules are cited as ownership anchors; behavior is defined by those modules as frozen at Phase 6.

---

## 1. Purpose

Runtime 1.0 is the deterministic distribution and boot substrate for Orae Aevara.

It is **not** science. Calendar and Cosmology scientific packages ride inside the Runtime Bundle; Runtime certifies their *presence and integrity*, not their scientific meaning.

Runtime answers:

> Given one Bundle root, can every shell load the same certified computational universe offline, with the same identity, the same witness, and the same PASS/FAIL?

---

## 2. Runtime Bundle

### 2.1 Roots

| Role | Path |
|------|------|
| Canonical assemble | `dist/runtime_bundle/` |
| Expo stage (copy) | `AstroApp/assets/runtime_bundle/` |
| Web stage (copy) | `dist/artifacts/frontend/assets/runtime_bundle/` |
| Desktop stage (copy) | `dist/artifacts/desktop/assets/runtime_bundle/` |

Shell stages are **byte copies** of canonical. They must not assemble, rebind, or invent members.

### 2.2 Directory layout

```
runtime_bundle/
  manifest.json
  engines/
    calendar/
      engine.wasm
      wasmManifest.json
      aevara_state.json
      artifact_pack.json
      witnesses/
        contract.freeze.lock.json
    cosmology/
      cosmology_bundle.zip
      pyodide/
        pyodide.js
        pyodide.asm.js
        pyodide.asm.wasm
        python_stdlib.zip
        pyodide-lock.json
        pyodide_runtime_provenance.json
  witnesses/
    bundle_manifest.sha256
    uaec_manifest.json
    .orae-cosmology-bundle-provenance.json
```

### 2.3 Canonical Pyodide index

Official upstream `loadPyodide({ indexURL })` members only:

| File | Role |
|------|------|
| `pyodide.js` | Loader |
| `pyodide.asm.js` | Asm glue |
| `pyodide.asm.wasm` | Interpreter WASM |
| `python_stdlib.zip` | Stdlib archive |
| `pyodide-lock.json` | Lockfile at index root |

**Forbidden (retired Phase 5):** `pyodide.wasm`, extracted `stdlib/`, `wheels/`, `wheels/pyodide-lock.json`.

### 2.4 Manifest

- Schema: `orae-runtime-bundle/v1`
- `runtime_version`: `"1.0"`
- `bundle_id`: deterministic tree hash of Bundle membership
- `engines.cosmology.interpreter.core_files`: exactly the five official index members
- Witness refs for Calendar freeze lock, UAEC, Cosmology package, Pyodide provenance

### 2.5 Provenance

| Artifact | Content |
|----------|---------|
| `pyodide_runtime_provenance.json` | Schema `orae-pyodide-runtime/v1`, pinned version, SHA-256 of each index member |
| Cosmology package provenance | Under `witnesses/` |
| UAEC manifest | Under `witnesses/` |

Provenance lists **canonical members only**. URL inventory reconstructs from manifest + provenance (no FS-walk leakage into certified identity).

### 2.6 Witnesses

| File | Role |
|------|------|
| `witnesses/bundle_manifest.sha256` | Bundle manifest witness digest (hex SHA-256) |

Recorded witness must equal live recomputation for certification PASS.

---

## 3. Runtime Contract

**Single source of truth:** `buildlib/runtime_bundle_contract.py`  
**Validator:** `buildlib/runtime_bundle_validator.py`

### Philosophy

- Structure first, hashes later.
- Contract validation runs **before** witness binding.
- Contract does not compute witness digests.
- Exactness over convenience: `core_files` must equal the official index list exactly.
- Retirement is enforced: forbidden files/dirs fail validation.

### Required directories

`engines/calendar`, `engines/cosmology`, `engines/cosmology/pyodide`, `witnesses`

### Required files (pre-bind)

Manifest, Calendar members, Cosmology zip, Pyodide index + provenance, UAEC manifest.  
Post-bind additionally requires `witnesses/bundle_manifest.sha256`.

### Validation rules (summary)

1. Required files and directories exist.
2. Every official Pyodide index member exists.
3. No forbidden compatibility artifacts exist.
4. Manifest engines / interpreter / `core_files` consistent with contract.
5. Provenance file present (content checked by Pyodide provenance assert).
6. Witness present when `require_witness=True`.

---

## 4. Witness System

### Generation

1. Assemble Bundle members.
2. Generate `manifest.json`.
3. Contract-validate (pre-bind).
4. `bind_witnesses()` computes digest and writes `witnesses/bundle_manifest.sha256`.
5. Contract-validate (post-bind) + completeness / provenance asserts.

### Algorithm guarantees (frozen)

- Digest is SHA-256 over a deterministic concatenation of relative paths and file bytes.
- Relative paths use Bundle-relative POSIX form.
- Ordering uses casefold-equivalent comparison (`compareBundleRelativePaths` / Python `casefold`) so Windows and Unix agree.
- Transport supplies bytes; algorithm is storage-independent (Filesystem ≡ URL).
- Sync Node helper and async transport path must agree.

### Identity guarantees

- Same tree ⇒ same witness ⇒ same Bundle identity semantics for certification.
- Transport medium does not change witness.
- Regenerating witness on an identical tree must not change the digest.

Witness **algorithm** is frozen. Instance digests change only when certified membership bytes change.

---

## 5. Runtime Certification Pipeline

Canonical build / certification order:

```
assemble Runtime Bundle members
        ↓
contract validation
        ↓
witness binding
        ↓
shell stage (copies only)
        ↓
Runtime Certification (G2-C) — certifyRuntimeBundleRoot()
        ↓
Browser Cold Boot — PYODIDE_BROWSER_BOOT_OK
        ↓
Runtime Invariants (release / CI — not normal build)
        ↓
Artifact Validation
        ↓
BUILD_PROJECT_OK
```

| Stage | Gate |
|-------|------|
| Contract Validation | Abort assemble / refuse bind |
| Witness Binding | Writes Bundle witness |
| Runtime Certification | Identity + integrity via bootstrap path |
| Browser Cold Boot | Packaged `loadPyodide({ indexURL })` works |
| Runtime Invariants | Architectural regression wall |
| Artifact Validation | Dist integrity |

Local bypasses (`ORAE_SKIP_CERTIFY`, `ORAE_SKIP_BROWSER_BOOT`) are development-only and must not be used for release certification.

---

## 6. RuntimeBootstrap and related modules

All under `AstroApp/src/runtime/bootstrap/`.

### BundleTransport

**Responsibility:** Obtain Bundle bytes and inventory from a root.  
**Kinds:** `filesystem` | `url`  
**Selection:** `createBundleTransport(bundleRoot)` — deterministic from root shape.  
**Boundary:** Transport does not decide PASS/FAIL policy; it does not hash with a private algorithm.

### RuntimeBundleVerifier

**Responsibility:** Compute witness digests; verify recorded witness and Bundle integrity.  
**Entry:** `verifyRuntimeBundleIntegrity(bundle, { transport, mode })`  
**Boundary:** Sole integrity verifier used by bootstrap and launcher.

### RuntimeBundleCertification

**Responsibility:** Canonical certification report for launcher / build (`certifyRuntimeBundleRoot`).  
**Pipeline:**

```
bundle root
  → load manifest / ResolvedRuntimeBundle
  → selectBootstrapTransport()
  → verifyRuntimeBundleIntegrity()
  → PASS | FAIL report
```

**Boundary:** No parallel verifier. No launcher-specific certification logic.

### RuntimeBootstrap

**Responsibility:** Resolve shell Bundle root, select transport, verify integrity, expose bootstrapped Bundle to the Runtime.  
**Central rule:**

```
selectBootstrapTransport(bundleRoot) → createBundleTransport(...)
verifyRuntimeBundleIntegrity(bundle, { transport })
```

**Boundary:** Shells resolve locations; Runtime verifies once through this path. No shell-specific verifiers.

### RuntimeBundleTransportEquivalence

**Responsibility:** Prove Filesystem ≡ URL for inventory, witness, and certification identity.  
**Boundary:** Gate / proof; does not alter algorithms.

### ResolvedRuntimeBundle

**Responsibility:** Typed handles to canonical members (`pyodide.asm.wasm`, `python_stdlib.zip`, etc.).  
**Boundary:** Distribution infrastructure, not Public ABI science.

---

## 7. Launcher

Launcher validation **is** Runtime certification:

- API: `certifyRuntimeBundleRoot()` (same as G2-C build certification).
- Must match RuntimeBootstrap on: Bundle ID, witness digest, transport label, PASS/FAIL, `RuntimeDeterminismError` failure families.
- Must not invent a second integrity path.

Parity is enforced by Runtime Invariants (Launcher Parity) and `tests/test_launcher_runtime_validation_parity.ts`.

---

## 8. Browser Boot

### Semantics

Packaged Runtime serves Pyodide from the Bundle index directory:

```
loadPyodide({ indexURL: "<bundle>/engines/cosmology/pyodide/" })
```

Success prints:

```
PYODIDE_BROWSER_BOOT_OK <python-version>
```

### Guarantees

| Guarantee | Meaning |
|-----------|---------|
| Offline / packaged | No CDN required for certified boot |
| Official layout | Upstream index filenames only |
| Cold boot | Fresh browser context loads interpreter |
| Gate | Build certification includes browser cold-boot after Runtime Certification |

Entrypoints: `AstroApp/scripts/certify_pyodide_browser_boot.ts`, `scripts/certify_pyodide_browser_boot.py`.

Node test loader may **assert** the canonical index; it must not repair or copy missing members.

---

## 9. Runtime Invariants

**Location:** `AstroApp/tests/runtime_invariants/`  
**Commands:** `npm run runtime-invariants` · `poetry run python scripts/runtime_invariants.py`  
**CI:** `.github/workflows/runtime-invariants.yml` (not part of normal `build_project`)

| Category | Protects |
|----------|----------|
| Bundle Identity | Deterministic Bundle ID / witness / certified membership |
| Witness Integrity | Algorithm stability; FS ≡ URL digest; rebind identity |
| BundleTransport | Deterministic selection; FS ↔ URL equivalence gate |
| Bootstrap Path | Sole pipeline `selectBootstrapTransport` → `verifyRuntimeBundleIntegrity`; no alternate verifiers |
| Launcher Parity | Launcher ≡ Bootstrap PASS/FAIL and identity |
| Browser Boot | Packaged `indexURL` cold-boot remains operational |
| Runtime Contract | Canonical layout; forbidden compat absent; `core_files` exact |
| Build Pipeline | Canonical order; contract-before-bind; invariants not in normal build |

These are architectural certification tests. They answer: **Is Runtime 1.0 still Runtime 1.0?**

---

## 10. Relationship to science

| Layer | Status |
|-------|--------|
| Cosmology | Scientifically frozen / certified (separate authority) |
| Calendar engine package | Contract-frozen science embedded in WASM/artifacts |
| Runtime 1.0 | Architecture-frozen distribution + boot substrate |

Apps, Oracle, Interpretation Engine, and UI evolve above both bedrock layers without redefining them.

---

## 11. Historical trail

OBS-3G2 phases B → C → 2 → 3 → 4 → 5 established this architecture. Those reports under `docs/development/` are historical. **This document + the Freeze declaration are governing law for Runtime 1.0.**
