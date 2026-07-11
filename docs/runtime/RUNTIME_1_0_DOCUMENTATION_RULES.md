# Runtime 1.0 — Documentation Rules

**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Tier 0 companion (OBS-3G2-D Phase 3)  
**Entry:** [`README.md`](./README.md)

Permanent terminology and provenance rules for Runtime documentation.  
Enforced by `poetry run python scripts/runtime_docs_validate.py` (not Runtime Certification).

---

## 1. Authority

| Tier | May define |
|------|------------|
| **Tier 0** | Runtime Bundle architecture, freeze, governance, release certificate, history |
| **Tier 1** | Kernel Runtime ABI / observation / execution ownership (R-series) |
| **Tier 2** | Historical archives only — never current law |

Only Tier 0 may use Bundle-law authority language (“canonical Runtime Bundle architecture”, sole Bundle authority, etc.).

---

## 2. Bundle vs Kernel

| Phrase | Means |
|--------|-------|
| Bundle Runtime / Runtime 1.0 (OBS-3G2) | Layout, contract, witness, transport, bootstrap, browser boot, launcher |
| Kernel Runtime (R-series) | ABI, backends, observation ownership, projections |

Neither replaces the other.

---

## 3. Architecture vs instance

| Stable (architecture) | Variable (instance) |
|-----------------------|---------------------|
| Runtime Version `1.0` | Bundle ID |
| Architecture Version `1.0` | Witness digest |
| Freeze ACTIVE | Package byte hashes |

The Release Certificate records the **first certified instance** and architecture birth state. Matching its Bundle ID is **not** required for Runtime 1.0 architecture affiliation.

---

## 4. UAEC wording

| Use | Avoid |
|-----|-------|
| UAEC assembly format | UAEC Runtime |
| UAEC artifact | UAEC architecture |
| Calendar package assembly | UAEC execution layer / substrate |

```
Calendar Engine → UAEC assembly → Runtime Bundle → Runtime 1.0 → Applications
```

---

## 5. Retired vocabulary (no silent resurrection)

May appear only in archives, forbidden-lists, or historical explanations:

- `pyodide.wasm` (alias)
- extracted `stdlib/`
- `wheels/` lock mirrors
- `ensureNodeBundleIndexLayout` / repair helpers
- dual topology as architecture
- CDN Runtime / Metro Runtime host as certified boot

---

## 6. Archives

Preserve. Do not delete construction history.  
Every archived file carries a Historical Archive Notice.
