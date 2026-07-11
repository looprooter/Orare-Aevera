# Runtime 1.0 — Versioning and Governance

**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Frozen (OBS-3G2 Phase 6)  
**Companions:** [`RUNTIME_1_0_FREEZE.md`](./RUNTIME_1_0_FREEZE.md), [`RUNTIME_1_0_ARCHITECTURE.md`](./RUNTIME_1_0_ARCHITECTURE.md)

---

## 1. Runtime version policy

### Runtime Version vs Architecture Version

| Field | Meaning |
|-------|---------|
| `runtime_version` (manifest) | Product Runtime lineage — currently `"1.0"` |
| Architecture Version | Structural/algorithmic generation — currently `1.0` (frozen) |
| Bundle ID / Witness | Instance digests of a specific assembled tree |

Architecture Version `1.0` is frozen. Changing Architecture Version requires **Runtime 2.0**.

---

### Patch releases (allowed under Runtime 1.0)

Examples:

- Bug fixes that preserve architecture, algorithms, and contracts
- Tooling, scripts, CI, developer UX
- Documentation corrections and historical reports
- Non-architectural rebuilds when scientific package bytes change under their own certification regimes

Patch work must leave:

- Runtime Bundle **structure** unchanged
- Witness **algorithm** unchanged
- BundleTransport / RuntimeBootstrap / certification **semantics** unchanged
- Runtime Invariants categories and intent unchanged

---

### Minor releases

Under Runtime 1.0 governance:

- **Minor releases must never modify Runtime 1.0 architecture.**
- Feature work belongs in layers above Runtime (apps, UI, interpretation, packaging shells that consume the frozen Bundle contract).

If a change would alter Bundle layout, witness algorithm, transport, bootstrap, certification meaning, launcher parity rules, browser boot contract, Runtime Contract, or invariant categories → it is **not** a minor Runtime release; it is Runtime 2.0 scoping.

---

### Major releases

| Release | Meaning |
|---------|---------|
| **Runtime 1.0** | Current frozen architecture (this document set) |
| **Runtime 2.0** | Only path for architectural change |

Runtime 2.0 must:

1. Explicitly supersede this freeze.
2. Produce a new Architecture Version.
3. Re-certify Bundle contract, witness, transport, bootstrap, launcher, browser boot, and invariants.
4. Generate a new release certificate lineage (Phase 7 artifact family under the new version).

---

## 2. Governance rules

1. **Freeze wins.** When code and docs disagree, restore code to the frozen architecture or open Runtime 2.0 — do not silently “fix” docs to a new architecture.
2. **One integrity path.** `selectBootstrapTransport` → `verifyRuntimeBundleIntegrity` / `certifyRuntimeBundleRoot` only.
3. **Contract before bind.** No witness without contract PASS.
4. **No compatibility revival.** Forbidden artifacts stay forbidden.
5. **Invariants are law enforcement.** Weakening or skipping them for convenience is a governance violation.
6. **Science is separate.** Runtime must not mutate Calendar / Cosmology scientific bytes to “make Runtime pass.”
7. **Shells are copies.** Staging must not reassemble or rebind canonical.
8. **One documentation authority path.** [`docs/runtime/README.md`](./README.md) is the sole entry point for Runtime Bundle law. Archives explain provenance; they are not law.
9. **No silent resurrection.** Historical compatibility artifacts are archived, not maintained. The following names are **retired Runtime concepts** (forbidden in active architecture; explanations belong in Tier 0 / History / archives only):
   - `pyodide.wasm` (alias)
   - extracted `stdlib/`
   - `wheels/` lock mirrors
   - compatibility aliases / repair staging
   - dual topology (legacy UAEC `/assets` + Bundle) as Runtime architecture
   - CDN Runtime loading as certified boot path  
   The **forbidden list remains in code** (`runtime_bundle_contract` / invariants). Do not reintroduce these as required members or repair helpers.
10. **UAEC placement.** UAEC is a **calendar artifact assembly format** consumed by Runtime Bundle generation. It is not Runtime architecture.

---

## 3. Repository guidance — frozen vs active

### Frozen (Runtime-owned)

Treat as immutable architecture unless Runtime 2.0:

| Path | Role |
|------|------|
| `buildlib/runtime_bundle_contract.py` | Contract SoT |
| `buildlib/runtime_bundle_validator.py` | Structural validator |
| `buildlib/runtime_bundle.py` | Assemble / bind / stage / resolve |
| `buildlib/pyodide_runtime.py` | Pyodide index staging + provenance |
| `AstroApp/src/runtime/bootstrap/BundleTransport.ts` | Transport |
| `AstroApp/src/runtime/bootstrap/RuntimeBundleVerifier.ts` | Witness / integrity |
| `AstroApp/src/runtime/bootstrap/RuntimeBundleCertification.ts` | Certification API |
| `AstroApp/src/runtime/bootstrap/RuntimeBootstrap.ts` | Bootstrap |
| `AstroApp/src/runtime/bootstrap/RuntimeBundleTransportEquivalence.ts` | FS↔URL gate |
| `AstroApp/src/runtime/bootstrap/ResolvedRuntimeBundle.ts` | Resolved handles |
| `AstroApp/src/runtime/bootstrap/RuntimeExecutionPolicy.ts` | Policy modes (certified semantics frozen) |
| `AstroApp/tests/runtime_invariants/**` | Architectural regression wall |
| `AstroApp/scripts/certify_runtime_build.ts` / `certify_runtime.py` | Build certification entry |
| `AstroApp/scripts/certify_pyodide_browser_boot.ts` | Browser boot gate |
| `scripts/certify_pyodide_browser_boot.py` | Browser boot wrapper |
| `scripts/runtime_invariants.py` | Invariants runner |
| `docs/runtime/**` | Governing Runtime 1.0 docs |

Staged Bundle *trees* are rebuild outputs; their **layout contract** is frozen even when instance digests change.

### Active development (above / beside Runtime)

Examples (non-exhaustive):

| Area | Notes |
|------|-------|
| App UI / Expo Router screens | May evolve freely if they consume Runtime handles |
| Oracle / Interpretation Engine | Above Runtime |
| Calendar science / Cosmology science | Own certification regimes; package into Bundle without changing Runtime architecture |
| Tauri / installer / store packaging | Shell distribution; must stage Runtime copies, not redefine layout |
| UAEC calendar package assembly | Active **member format** feeding Bundle generation — not Runtime architecture |
| UAEC migration / dual-topology docs | Historical — see `docs/development/archive/runtime/` |
| General tests unrelated to Runtime architecture | Active |

### Historical (not governing law)

OBS-3G2 construction reports live under `docs/development/archive/runtime/OBS-3G2/`.  
Live `docs/development/OBS_3G2_D_*.md` files are documentation-governance records only.  
None of these authorize architectural drift.

---

## 4. Commands that enforce governance

```bash
# Contract + assemble (via build / assemble paths)
poetry run python -c "from buildlib.runtime_bundle import assemble_runtime_bundle; assemble_runtime_bundle(rebuild=True)"

# Runtime Certification
poetry run python AstroApp/scripts/certify_runtime.py

# Browser Cold Boot
poetry run python scripts/certify_pyodide_browser_boot.py

# Launcher parity
cd AstroApp && npx tsx tests/test_launcher_runtime_validation_parity.ts

# Runtime Invariants (release / CI)
poetry run python scripts/runtime_invariants.py
```

Release posture: all of the above PASS before shipping a Runtime-bearing build.

---

## 5. Governance milestones

| Milestone | Purpose |
|-----------|---------|
| **OBS-3G2 Phase 7** | Runtime Release Certificate — **complete** |
| **OBS-3G2-D** | Documentation consolidation / historical preservation — in progress |
