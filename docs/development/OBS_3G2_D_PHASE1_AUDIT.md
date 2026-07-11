# OBS-3G2-D Phase 1 — Runtime Documentation & Repository Audit

**Phase:** OBS-3G2-D Phase 1 (Audit Pass)  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2 Phase 7 complete; Architecture Frozen; Release Certificate issued  
**Status:** Complete (audit only)  
**Date:** 2026-07-11  
**Constraint:** No Runtime implementation, Bundle, witness, certification, or scientific modifications during this phase.

---

## 1. Audit Summary

Runtime 1.0 **implementation** is frozen and intact. Documentation is **not** yet consolidated.

The dominant finding is **dual authority ambiguity** inside `docs/runtime/`:

| Layer | Governing set today | Claims “Canonical” |
|-------|---------------------|--------------------|
| **OBS-3G2 Bundle Runtime** (distribution / boot / contract / witness) | `RUNTIME_1_0_FREEZE.md`, `RUNTIME_1_0_ARCHITECTURE.md`, `RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md`, `runtime_release_certificate.*` — listed by `docs/runtime/README.md` | Yes (Phase 6–7) |
| **R-5E Kernel Runtime** (ABI / backends / observation / SDK) | `RUNTIME_SPECIFICATION.md`, `RUNTIME_CONSTITUTION.md`, `RUNTIME_PHILOSOPHY.md`, `RUNTIME_GLOSSARY.md`, `RUNTIME_EVOLUTION_POLICY.md`, `RUNTIME_1_0_CERTIFICATION.md`, `RUNTIME_1_0_SNAPSHOT.md` | Yes (R-5E, 2026-07-08) |
| **OBS-3 Bundle format drafts** | `RUNTIME_BUNDLE_FORMAT.md`, `RUNTIME_DISTRIBUTION_SPECIFICATION.md`, `RUNTIME_ARTIFACT_SPECIFICATION.md` | Claim Canonical / Frozen design — but still describe **pre–Phase 5** layout (`pyodide.wasm`, extracted `stdlib/`, wheels aliases) |

A future developer asking “which document is authoritative?” currently gets **three answers**. That is exactly the ambiguity OBS-3G2-D exists to remove.

### Additional headline findings

1. **OBS-3G2 construction reports remain live** under `docs/development/` (19 files). They should become historical archives, not competing law.
2. **UAEC remains an active build member** (`assemble_unified_bundle`, `validate_uaec_export`, `witnesses/uaec_manifest.json`) but many docs still describe UAEC as primary architecture / dual topology / CDN Pyodide era.
3. **Retired compatibility code is gone from implementation**; references remain only as **forbidden-lists / historical reports** (correct). `ensureNodeBundleIndexLayout` is absent from code; only docs/tests mention it.
4. **Release certificate vs live Bundle instance:** Phase 7 certificate recorded Bundle ID `33450a6c…` / witness `d57924aa…`. Current staged tree shows a **different instance** digest (`42d2c6ba…` / `ae916436…`) with `runtime_version` still `1.0`. This does **not** imply architecture drift by itself (rebuild with changed package bytes), but D-2 must clarify certificate **architecture** vs **instance** semantics and keep the certificate discoverable without implying every future tree must match that one digest.
5. **No OBS_3G2_PHASE1_AUDIT.md** exists; early audit trail is `OBS_3G2_RUNTIME_BUNDLE_ARCHITECTURE_AUDIT.md` + A5/A6 investigations.

### Runtime integrity during this audit

| Check | Result |
|-------|--------|
| Runtime implementation edited? | **No** |
| Runtime Bundle assembly edited? | **No** |
| Contracts / invariants / bootstrap edited? | **No** |
| Witness algorithm edited? | **No** |
| This phase regenerated Bundle? | **No** |

---

## 2. Canonical Documentation Map

### 2.1 Proposed governing set (Bundle Runtime — OBS-3G2)

Keep top-level under `docs/runtime/` as **sole distribution/boot law**:

| Document | Status | Action (D-2) |
|----------|--------|--------------|
| `docs/runtime/README.md` | Canonical index (partial) | **Expand** — authority hierarchy + layer map + archive pointers |
| `RUNTIME_1_0_FREEZE.md` | Canonical freeze | **Keep** |
| `RUNTIME_1_0_ARCHITECTURE.md` | Canonical architecture | **Keep** |
| `RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md` | Canonical governance | **Keep** |
| `runtime_release_certificate.md` | Canonical birth certificate (human) | **Keep** |
| `runtime_release_certificate.json` | Canonical birth certificate (machine) | **Keep** |
| `RUNTIME_1_0_HISTORY.md` | **Missing** | **Create** in D-2 |

### 2.2 Kernel Runtime documents (R-5E) — clarify, do not delete blindly

These describe a **different layer** (kernel ABI / observation ownership). They must not compete with Bundle freeze docs.

| Document | Status today | Recommended action (D-2) |
|----------|--------------|---------------------------|
| `RUNTIME_SPECIFICATION.md` | Claims sole “Canonical” Runtime reference | **Relabel** as Kernel Runtime (R-5E) historical-or-layer-canonical; remove “sole authoritative Runtime” wording; point to Bundle freeze for distribution |
| `RUNTIME_CONSTITUTION.md` | Canonical (R-5E) | **Relabel** / nest under Kernel section in README |
| `RUNTIME_PHILOSOPHY.md` | Canonical | Same |
| `RUNTIME_GLOSSARY.md` | Canonical | Same; scrub stale UAEC/Metro dual-path language or mark historical |
| `RUNTIME_EVOLUTION_POLICY.md` | Canonical | Align with `RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md` or demote as superseded for Bundle concerns |
| `RUNTIME_1_0_CERTIFICATION.md` | R-5E certification | **Historical certification record** (kernel) — keep, not Bundle law |
| `RUNTIME_1_0_SNAPSHOT.md` | Gold master (R-5E) | Historical snapshot — archive or relabel |

### 2.3 Bundle format docs — superseded by Phase 5/6 architecture

| Document | Status today | Action (D-2) |
|----------|--------------|--------------|
| `RUNTIME_BUNDLE_FORMAT.md` | Claims Canonical; lists `pyodide.wasm` / `stdlib/` | **Archive** (contradicts frozen layout) |
| `RUNTIME_DISTRIBUTION_SPECIFICATION.md` | Claims Canonical; Phase 5 aliases as “temporary” | **Archive** or rewrite from `RUNTIME_1_0_ARCHITECTURE.md` only |
| `RUNTIME_ARTIFACT_SPECIFICATION.md` | Frozen design; pre-bootable layout; UAEC dual narrative | **Archive** |
| `RUNTIME_FREEZE_READINESS_AUDIT.md` | Already marked historical (superseded by R-5E cert) | **Archive** |
| `OBS_3DA_CONSUMPTION_AUDIT.md` | Pre-integration dual topology | **Archive** |

### 2.4 Development Runtime / OBS reports

| Document class | Examples | Action (D-2) |
|----------------|----------|--------------|
| OBS-3G2 Phase 2–7 reports | `OBS_3G2_PHASE*.md` | **Archive** → `docs/development/archive/runtime/OBS-3G2/` |
| OBS-3G2 B/B.6/C/A5/A6 audits | `OBS_3G2_B*.md`, `OBS_3G2_A*.md`, architecture audit | **Archive** same tree |
| Pre-G2 OBS Runtime reports | `OBS_3DC*`, `OBS_3DD*`, `OBS_3DE*`, `OBS_3DF*`, `OBS_3E*`, `OBS_3F*`, `OBS_3G_*`, `OBS_2_*` | **Archive** → `docs/development/archive/runtime/OBS-3/` (or keep index only) |
| R-series migration docs | `RUNTIME_MIGRATION_HISTORY.md`, `RUNTIME_COMPATIBILITY_INVENTORY.md`, `RUNTIME_FREEZE_CERTIFICATION.md`, ABI/public API/observability | **Archive** → `docs/development/archive/runtime/R-series/` |
| Build pipeline docs | `ORAE_AEVARA_BUILD_PIPELINE.md`, `BUILD_GRAPH.md` | **Review in D-2** — update active sections to cite Bundle freeze; archive migration-only sections |

### 2.5 Already archived

`docs/archive/*` packaging/runtime dependency docs remain archive — no promotion to canonical.

---

## 3. Archive Plan

**Proposed root:** `docs/development/archive/runtime/`

### 3.1 OBS-3G2 construction trail

| Current location | Proposed archive location | Reason |
|------------------|---------------------------|--------|
| `docs/development/OBS_3G2_RUNTIME_BUNDLE_ARCHITECTURE_AUDIT.md` | `…/OBS-3G2/OBS_3G2_RUNTIME_BUNDLE_ARCHITECTURE_AUDIT.md` | Pre-Phase-2 root-cause audit (cert PASS / boot FAIL) |
| `docs/development/OBS_3G2_A5_RUNTIME_BUNDLE_FAILURE_INVESTIGATION.md` | `…/OBS-3G2/` | Investigation history |
| `docs/development/OBS_3G2_A6_RUNTIME_STATE_AUDIT.md` | `…/OBS-3G2/` | State audit history |
| `docs/development/OBS_3G2_B_IMPLEMENTATION_REPORT.md` | `…/OBS-3G2/` | Bundle determinism construction |
| `docs/development/OBS_3G2_B5_BOOTSTRAP_VERIFICATION_AUDIT.md` | `…/OBS-3G2/` | Bootstrap audit |
| `docs/development/OBS_3G2_B6_IMPLEMENTATION_REPORT.md` | `…/OBS-3G2/` | B.6 umbrella |
| `docs/development/OBS_3G2_B6_{1..6}_IMPLEMENTATION_REPORT.md` | `…/OBS-3G2/` | Transport / equivalence / launcher parity history |
| `docs/development/OBS_3G2_C_IMPLEMENTATION_REPORT.md` | `…/OBS-3G2/` | Build certification wiring |
| `docs/development/OBS_3G2_PHASE2_PYODIDE_INDEX_ALIGNMENT.md` | `…/OBS-3G2/` | Phase 2 history |
| `docs/development/OBS_3G2_PHASE3_RUNTIME_HARDENING.md` | `…/OBS-3G2/` | Phase 3 history |
| `docs/development/OBS_3G2_PHASE4_RUNTIME_INVARIANTS.md` | `…/OBS-3G2/` | Phase 4 history |
| `docs/development/OBS_3G2_PHASE5_COMPATIBILITY_RETIREMENT.md` | `…/OBS-3G2/` | Phase 5 history |
| `docs/development/OBS_3G2_PHASE6_RUNTIME_ARCHITECTURE_LOCK.md` | `…/OBS-3G2/` | Phase 6 history |
| `docs/development/OBS_3G2_PHASE7_RUNTIME_RELEASE_CERTIFICATE.md` | `…/OBS-3G2/` | Phase 7 history (certificate **artifacts** stay in `docs/runtime/`) |

Add archive README: “Historical only — not Runtime law. Law lives in `docs/runtime/`.”

Optional: stamp each archived file with a header:

```markdown
> **Historical record.** Not authoritative for Runtime 1.0.
> Canonical: docs/runtime/README.md
```

### 3.2 Superseded `docs/runtime/` drafts

| Current | Proposed | Reason |
|---------|----------|--------|
| `RUNTIME_BUNDLE_FORMAT.md` | `docs/runtime/archive/` or `docs/development/archive/runtime/pre-freeze/` | Pre–Phase 5 layout |
| `RUNTIME_DISTRIBUTION_SPECIFICATION.md` | same | Temporary alias language |
| `RUNTIME_ARTIFACT_SPECIFICATION.md` | same | Design-era UAEC/CDN narrative |
| `RUNTIME_FREEZE_READINESS_AUDIT.md` | same | Already superseded |
| `OBS_3DA_CONSUMPTION_AUDIT.md` | same | Dual topology era |

### 3.3 References after archive

- `docs/runtime/README.md` should list archive folder once.
- `RUNTIME_1_0_HISTORY.md` should cite archived Phase reports by relative archive path.
- Do **not** leave Phase reports linked as “how Runtime works now.”

---

## 4. UAEC Retirement Plan

### 4.1 Active (must remain — not “delete UAEC”)

| Artifact / flow | Role in Runtime 1.0 |
|-----------------|---------------------|
| `buildlib/uaec.py` → `assemble_unified_bundle()` | Calendar package assembly feeding Bundle members |
| `buildlib/validate_uaec_export.py` | Export/validation helper still invoked from build |
| `witnesses/uaec_manifest.json` in Runtime Bundle | Required contract member / provenance chain |
| Manifest `integrity.uaec_member` / witness refs | Identity surface |
| `dist/artifacts/unified/` | Build intermediate calendar package source |

**Retirement meaning for D-2:** stop calling UAEC the **architecture**. Prefer language:

> “Calendar package assembly (`orae-uaec/v1` members) is an input to the Runtime Bundle.”

UAEC is a **member format**, not the Runtime.

### 4.2 Historical (archive / relabel)

| Topic | Where it appears | Action |
|-------|------------------|--------|
| Dual topology (UAEC `/assets/wasm/` + Runtime Bundle) | `OBS_3DA_CONSUMPTION_AUDIT`, artifact specs, substrate docs | Archive; README note |
| CDN Pyodide as default Runtime boot | Older OBS / artifact audits | Archive |
| “UAEC preserved” as primary build story | `RUNTIME_DISTRIBUTION_SPECIFICATION` | Replace with Bundle-first narrative in canonical docs only |
| Metro UAEC host as Runtime architecture | Consumption audits | Archive |
| Migration “Option B” UAEC relationship essays | Artifact/distribution specs | Archive |

### 4.3 Retire-candidate (docs/comments only — no code delete in D)

| Candidate | Notes |
|-----------|-------|
| Docs instructing staging of `pyodide.wasm` / `stdlib/` / `wheels/` | Contradict Phase 5; archive/rewrite |
| Docs describing `ensureNodeBundleIndexLayout` as required | Retired; archive |
| Narrative that hash-only certification equals bootability | Explicitly repudiated by Phase 2–3; capture in HISTORY |

### 4.4 Code cleanup candidates (list only — do not modify in D-1)

| Item | Classification |
|------|----------------|
| `buildlib/uaec.py` | **Active** — keep |
| `validate_uaec_export` | **Active** — keep until packaging redesign (not D) |
| Handle name `pyodide_wasm` pointing at `pyodide.asm.wasm` | Cosmetically legacy name; optional rename = Runtime 2.0 or careful patch under freeze rules |
| Forbidden-list mentions of `pyodide.wasm` | **Active enforcement** — keep |

---

## 5. Code Cleanup Candidates

**Audit only — no removals.**

### 5.1 Confirmed clean (no active architecture)

| Check | Result |
|-------|--------|
| `ensureNodeBundleIndexLayout` in source | **Absent** (mentioned only in invariants + historical docs) |
| Staged `pyodide.wasm` / `stdlib/` / `wheels/` | **Absent** from Bundle tree |
| `PYODIDE_COMPAT_ALIASES` | **Absent** from `buildlib` |
| Duplicate Runtime Contract modules | Single SoT: `runtime_bundle_contract.py` + validator |

### 5.2 Stale / risky documentation as code-adjacent debt

| Risk | Location | Severity |
|------|----------|----------|
| Pre–Phase 5 layout presented as Canonical | `RUNTIME_BUNDLE_FORMAT.md`, distribution/artifact specs | **High** — false authority |
| R-5E docs claim sole Runtime authority | `RUNTIME_SPECIFICATION.md` | **High** — conflicts with README freeze set |
| Consumption audit still describes CDN + legacy UAEC paths as current | `OBS_3DA_CONSUMPTION_AUDIT.md` | Medium |
| Migration history points readers to R-5E set as “start here” | `RUNTIME_MIGRATION_HISTORY.md` | Medium |

### 5.3 Optional future code hygiene (not D; freeze-aware)

| Item | Note |
|------|------|
| Rename `pyodide_wasm` handle → `pyodide_asm_wasm` | Patch-class only if architecture unchanged; prefer defer |
| Dead Metro UAEC routes if unused | Verify before touch; packaging, not Bundle law |

### 5.4 Duplicate contract risk

No second handwritten required-file list found in active `buildlib` beyond the contract module. **TS invariants** intentionally mirror contract constants — acceptable, but D-2 README should state Python contract remains SoT.

---

## 6. Documentation Consolidation Plan

### D-2 recommended sequence

1. **Write `docs/runtime/RUNTIME_1_0_HISTORY.md`**  
   Origin → cert PASS / boot FAIL lesson → Phases 2–7 → final state. Cite archives.
2. **Rewrite `docs/runtime/README.md` authority hierarchy**  
   - Tier 0: Freeze + Architecture + Governance + Release Certificate (+ History)  
   - Tier 1 (optional): Kernel Runtime (R-5E) clearly labeled as **kernel ABI**, not Bundle law  
   - Tier 2: Archives  
3. **Relabel or archive competing Canonical claims** in R-5E / format docs.  
4. **Move OBS-3G2 reports** to `docs/development/archive/runtime/OBS-3G2/` with historical headers.  
5. **UAEC language pass** on remaining active docs (governance, architecture already mostly correct).  
6. **Optional:** `AstroApp/tests/runtime_invariants` or a tiny `scripts/check_runtime_docs.py` asserting canonical files exist and archive README exists — **docs test only**, no Bundle touch.  
7. **D-3:** Final Runtime 1.0 Closure Report confirming consolidation complete.

### Documents to merge / rename / preserve

| Action | Documents |
|--------|-----------|
| Preserve as Bundle law | Freeze, Architecture, Versioning, Release Certificate JSON/MD, README |
| Create | `RUNTIME_1_0_HISTORY.md` |
| Relabel (keep in `docs/runtime/` or `docs/runtime/kernel/`) | Specification, Constitution, Philosophy, Glossary, Evolution, R-5E Certification/Snapshot |
| Archive | Bundle Format, Distribution Spec, Artifact Spec, Freeze Readiness, OBS_3DA, all OBS-3G2 phase/B/C/A reports, R-series migration docs |
| Delete candidate | **None recommended** in D-2 — prefer archive over delete |

### Explicit non-goals (carry forward)

Do not modify: `buildlib/runtime_bundle*.py`, `pyodide_runtime.py`, `AstroApp/src/runtime/bootstrap/**`, `AstroApp/tests/runtime_invariants/**` (except optional docs-existence invariant if explicitly approved), `wasm/**`, Bundle ID/witness regeneration for doc reasons.

---

## 7. Runtime Integrity Check

### Proposed OBS-3G2-D actions must not change

| Surface | Allowed in D? |
|---------|----------------|
| Bundle ID | No |
| Witness algorithm / digest (for doc work) | No |
| Runtime certification semantics | No |
| Browser boot contract | No |
| Runtime invariants categories (except optional docs index check) | No |
| Scientific artifacts | No |

### Instance note (informational)

| Field | Phase 7 certificate | Current staged tree (audit observation) |
|-------|---------------------|-----------------------------------------|
| `runtime_version` | `1.0` | `1.0` |
| Bundle ID | `33450a6cfdf6465bb30c9b67b575231a771c7ec27359511d1e959f6556a15452` | `42d2c6ba1cb06f75a91f7b9cf781331219f16fb0595a6fc8aadef2abda89f6f7` |
| Witness | `d57924aac8028b74de823532fb9ffaf084a26ba6407e48b91a18843ab5490289` | `ae9164365731aa1b126d9396bb25c3bf672862e9a94c9cc381d3e19e0063883f` |

**Interpretation for D-2:** Treat the Release Certificate as the **architecture birth record** for Runtime 1.0 generation OBS-3G2; clarify that instance digests may change when certified package bytes change without Architecture Version change. Do not “fix” the certificate by regenerating Bundle during documentation work.

---

## 8. Files Inspected (scope)

| Area | Inspected |
|------|-----------|
| `docs/runtime/` | All 18 files |
| `docs/development/OBS_3G2_*.md` | 19 files |
| `docs/development/RUNTIME_*.md` | 9 files |
| Related OBS-3* / OBS-2 Runtime reports | Listed via inventory |
| `docs/archive/*` Runtime packaging | Noted as already archived |
| `buildlib/` UAEC + Runtime modules | Reference classification |
| Compat search | `pyodide.wasm`, `ensureNodeBundleIndexLayout`, `PYODIDE_COMPAT`, wheels lock |
| Scripts / CI | Presence of invariants workflow + certify scripts (active) |

---

## 9. Risks Discovered

| Risk | Impact | Mitigation in D-2 |
|------|--------|-------------------|
| Multiple “Canonical” Runtime docs | Wrong implementation decisions | Authority hierarchy in README + demote/archive |
| Pre–Phase 5 layout still published as format law | Reintroduction of aliases | Archive format/distribution/artifact specs |
| UAEC still read as architecture | Confusion with Bundle | Terminology pass |
| Certificate instance ≠ current tree | False “Runtime broken” alarms | History/certificate wording on architecture vs instance |
| Over-archiving R-5E kernel docs | Loss of ABI guidance | Relabel as Kernel layer, don’t delete |

---

## 10. Recommended OBS-3G2-D Sequence

| Sub-phase | Purpose |
|-----------|---------|
| **D-1** | This audit — **complete** |
| **D-2** | Consolidation + archive moves + README/HISTORY + UAEC language + optional docs integrity check |
| **D-3** | Final Runtime 1.0 Closure Report — “construction complete → foundational infrastructure” |

---

## 11. Confirmation — Runtime 1.0 Untouched

OBS-3G2-D Phase 1 created **only** this audit document.

No edits to:

- Runtime Bundle assembly / contract / validator / Pyodide staging  
- Bootstrap / transport / verifier / certification APIs  
- Runtime Invariants suite  
- WASM / scientific packages  
- Bundle membership for the purpose of this phase  

**Goal of remaining D work:** make the repository story:

```
COSMOLOGY → Runtime 1.0 → Calendar → Oracle → Interpretation → Application
```

with Runtime readable as **foundation**, not a project under construction.
