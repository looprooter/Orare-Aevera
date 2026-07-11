# OBS-3G2-D Phase 3 — Runtime Terminology & Provenance Polish

**Phase:** OBS-3G2-D Phase 3  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2-D Phase 2 complete  
**Status:** Complete  
**Date:** 2026-07-11  
**Constraint:** Documentation governance only — Runtime implementation untouched

---

## Mission

Final language-level audit after documentation consolidation so active docs tell exactly one Runtime 1.0 story:

Runtime 1.0 is frozen infrastructure; Tier 0 defines Bundle law; Tier 1 documents Kernel concepts; archives preserve construction provenance; the Release Certificate records birth-instance digests without locking architecture identity to those digests.

---

## Deliverables

| Path | Role |
|------|------|
| `docs/runtime/RUNTIME_1_0_DOCUMENTATION_RULES.md` | Permanent terminology / provenance rules |
| `docs/development/OBS_3G2_D_PHASE3_RUNTIME_TERMINOLOGY_POLISH.md` | This report |
| `scripts/runtime_docs_validate.py` | Extended repository documentation invariant |

### Polished (active docs)

| Path | Change |
|------|--------|
| `docs/runtime/README.md` | Linked Documentation Rules into Tier 0 table |
| `docs/runtime/RUNTIME_SPECIFICATION.md` | UAEC-shaped projection = format only |
| `docs/runtime/RUNTIME_GLOSSARY.md` | Projection wording — format, not architecture |
| `docs/runtime/RUNTIME_PHILOSOPHY.md` | UAEC as calendar package assembly, not dual source topology |
| `docs/runtime/RUNTIME_1_0_SNAPSHOT.md` | Providers line — UAEC-shaped health projections |
| `docs/runtime/runtime_release_certificate.json` | `architecture_vs_instance` + digest match NOT required |
| `docs/development/ARCHITECTURE_FREEZE_CYCLE.md` | Status → “Governing methodology” (not competing Canonical Runtime claim) |

Archives were **not** deleted or relocated further. Provenance preserved.

---

## Audit results

### 1. Authority language

| Check | Result |
|-------|--------|
| Competing “Canonical Runtime specification” / sole Runtime reference in active Tier 1 | **PASS** — Tier 1 docs scoped as Kernel |
| Tier 0 may use Bundle-law authority | **PASS** — README / Architecture / Freeze / Governance |
| `RUNTIME_SPECIFICATION.md` as canonical Bundle law | **Absent** |

### 2. Retired architecture vocabulary

| Term | Active (non-archive) use |
|------|--------------------------|
| `pyodide.wasm` / extracted `stdlib/` / `wheels/` | Forbidden lists / governance only |
| `ensureNodeBundleIndexLayout` | Historical / Phase D reports / archives |
| dual topology / CDN Runtime / Metro Runtime host as certified boot | Archives + forbid lists only |

### 3. UAEC wording

Required relationship documented in Tier 0 README and Documentation Rules:

```
Calendar Engine → UAEC assembly → Runtime Bundle → Runtime 1.0 → Applications
```

Avoided as active architecture: UAEC Runtime / UAEC architecture / UAEC substrate / UAEC execution layer.

### 4. Certificate semantics

| Identity | Stable? | Fields |
|----------|---------|--------|
| Architecture | Yes | Runtime Version 1.0, Architecture Version 1.0, Freeze ACTIVE |
| Certified instance | Variable | Bundle ID, Witness, package byte hashes |

Phase 7 birth instance (`33450a6c…` / `d57924…`) and later certified rebuilds with different digests are both valid Runtime 1.0 **architecture**. Matching certificate Bundle ID is **not** required for architecture affiliation.

### 5. Documentation regression invariant

```bash
poetry run python scripts/runtime_docs_validate.py
```

```
RUNTIME_DOCS_VALIDATE_OK
  Authority: docs/runtime/README.md
  Certificate: present
  History: present
  Archive: present
  No retired Runtime terminology (active): PASS
```

Checks:

- Tier 0 documents present (including Documentation Rules)
- Archive indexes present (`OBS-3G2`, `OBS-3`, `R-series`, `pre-freeze`)
- Certificate JSON carries `architecture_vs_instance`
- Verification hints state digest match is NOT required
- Competing Bundle-law claims blocked outside Tier 0
- Retired-as-current phrases blocked outside allowlisted provenance / forbid-list docs
- OBS-3G2 construction reports must remain archived (`OBS_3G2_D_*` stay live)

This is a **repository** invariant, not a Runtime Certification gate.

---

## Runtime integrity (Phase 3)

| Surface | Changed? |
|---------|----------|
| Runtime implementation (`buildlib/runtime_bundle*`, bootstrap, invariants) | **NO** (Phase 3 did not edit these) |
| Bundle ID / Witness algorithm / certification pipeline | **NO** |
| Scientific artifacts | **NO** (Phase 3 scope) |

Any pre-existing working-tree churn outside `docs/**` and `scripts/runtime_docs_validate.py` is outside this phase.

---

## Deviations / intentional exceptions

| Item | Disposition |
|------|-------------|
| Forbidden-list mentions of retired paths in Tier 0 | **Allowed** — enforcement language, not current architecture |
| D-phase audit/consolidation reports mentioning retired terms | **Allowed** — provenance explanations |
| Archives retaining full historical vocabulary | **Preserved by design** — do not over-clean |
| Optional Documentation Rules doc | **Created** — beneficial permanent reference |

No additional archive relocation required in Phase 3.

Authority hierarchy unchanged from Phase 2 (Tier 0 / 1 / 2); Documentation Rules added as Tier 0 companion.

---

## Remaining roadmap

| Phase | Status |
|-------|--------|
| OBS-3G2-D Phase 1 — Audit | COMPLETE |
| OBS-3G2-D Phase 2 — Documentation Consolidation | COMPLETE |
| OBS-3G2-D Phase 3 — Terminology & Provenance Polish | **COMPLETE** |
| OBS-3G2-D Phase 4 — Final Runtime Closure Validation | NEXT |
| OBS-3G2-D Phase 5 — Runtime 1.0 Closure Report | FINAL |

---

## Success condition

A new developer reading the repository encounters one Runtime 1.0 story:

1. Frozen infrastructure (Tier 0)
2. Kernel concepts documented separately (Tier 1)
3. Construction history preserved in archives (Tier 2)
4. Certificate = provenance of first certified instance + architecture birth state
5. Architectural change requires Runtime 2.0
6. Scientific behavior remains outside Runtime’s computational authority
