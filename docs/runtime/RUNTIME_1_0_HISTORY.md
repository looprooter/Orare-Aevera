# Runtime 1.0 — History (Lineage)

**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Tier 0 — Governing lineage (OBS-3G2-D)  
**Companions:** [`README.md`](./README.md), [`RUNTIME_1_0_FREEZE.md`](./RUNTIME_1_0_FREEZE.md), [`runtime_release_certificate.md`](./runtime_release_certificate.md)

This document is the bridge between **active Runtime law** and **archived construction history**.  
Read this before opening documents under `docs/development/archive/runtime/`.

---

## 1. Runtime Origin (R-series)

Before the Runtime Bundle existed as frozen distribution infrastructure, Runtime work focused on **kernel ownership**:

- Execution ownership (who may run engines)
- Observation ownership (single truth producers)
- Public ABI / Application SDK boundaries
- Retirement of compatibility execution chains

That lineage produced the **Kernel Runtime** documentation set (R-5E certification era): specification, constitution, philosophy, glossary, and kernel certification records.

Those documents remain valuable for **kernel ABI and observation concepts**.  
They do **not** define Runtime Bundle layout, witness algorithm, BundleTransport, or browser boot law.

---

## 2. OBS Migration Era (OBS-3 / OBS-3G)

Observatory migration introduced distribution concerns:

- Runtime Bundle experiments
- UAEC as calendar package assembly feeding larger packaging
- Pyodide staging evolution
- Shell staging and offline certification attempts

This era established that **Calendar package assembly** and **Runtime Bundle** are related but not identical.

Historical records: `docs/development/archive/runtime/OBS-3/`

---

## 3. OBS-3G2 Construction — Runtime 1.0 Hardening

OBS-3G2 closed the gap between “hashes look valid” and “Runtime actually boots.”

### The decisive lesson

Early investigation found cases where:

- Runtime Certification could **PASS**, yet
- Packaged browser boot could **FAIL**

**Structural validity and executable validity are separate requirements.**  
Runtime 1.0 therefore requires contract completeness, witness integrity, **and** browser cold-boot.

Historical investigation: archived under `docs/development/archive/runtime/OBS-3G2/`  
(e.g. architecture audit, A5/A6 failure investigations).

### Construction phases

| Phase | Established |
|-------|-------------|
| **OBS-3G2 B / B.6 / C** | Deterministic Bundle, transport-independent verification, launcher parity, build certification |
| **Phase 2** | Official Pyodide `indexURL` layout — packaged boot without repair shims |
| **Phase 3** | Runtime Contract before bind; browser cold-boot as a certification gate |
| **Phase 4** | Runtime Invariants — permanent architectural regression wall |
| **Phase 5** | Compatibility retirement — one layout; no aliases/mirrors/self-repair |
| **Phase 6** | Architecture freeze — Runtime 1.0 immutable without Runtime 2.0 |
| **Phase 7** | Release Certificate — birth record of Runtime 1.0 |
| **OBS-3G2-D** | Documentation consolidation, terminology polish, repository closure |
| **OBS-3G2-D Phase 5** | Permanent Closure Report — historical endpoint of the program |

Detailed construction reports (non-law):  
`docs/development/archive/runtime/OBS-3G2/`

Permanent closure record:  
[`docs/development/archive/runtime/OBS-3G2-D/OBS_3G2_D_PHASE5_RUNTIME_CLOSURE_REPORT.md`](../development/archive/runtime/OBS-3G2-D/OBS_3G2_D_PHASE5_RUNTIME_CLOSURE_REPORT.md)

---

## 4. Final State

Runtime 1.0 is:

- **frozen** ([`RUNTIME_1_0_FREEZE.md`](./RUNTIME_1_0_FREEZE.md))
- **certified** ([`runtime_release_certificate.md`](./runtime_release_certificate.md))
- **immutable without Runtime 2.0**
- **foundational infrastructure** for layers above it

Governing architecture: [`RUNTIME_1_0_ARCHITECTURE.md`](./RUNTIME_1_0_ARCHITECTURE.md)  
Governance / versioning: [`RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md`](./RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md)

### Architecture vs instance

| Concept | Meaning |
|---------|---------|
| Runtime Version `1.0` | Product lineage |
| Architecture Version `1.0` | Frozen structure / algorithms / contracts |
| Bundle ID / Witness | Digests of a **specific assembled instance** |

The Release Certificate records the first certified Runtime 1.0 **instance** under the frozen architecture.  
Later rebuilds may produce different Bundle IDs / witnesses while remaining Runtime 1.0 **architecture**, provided the frozen architecture is preserved.

---

## 5. Repository narrative

```
COSMOLOGY
    ↓
Runtime 1.0
    ↓
Calendar
    ↓
Oracle
    ↓
Interpretation
    ↓
Application
```

Runtime is no longer a construction project.  
Runtime is foundation.

Program closure: [`docs/development/archive/runtime/OBS-3G2-D/OBS_3G2_D_PHASE5_RUNTIME_CLOSURE_REPORT.md`](../development/archive/runtime/OBS-3G2-D/OBS_3G2_D_PHASE5_RUNTIME_CLOSURE_REPORT.md)

---

## 6. Where to read next

| Need | Document |
|------|----------|
| Start here | [`README.md`](./README.md) |
| What is frozen | [`RUNTIME_1_0_FREEZE.md`](./RUNTIME_1_0_FREEZE.md) |
| Bundle / boot / certification architecture | [`RUNTIME_1_0_ARCHITECTURE.md`](./RUNTIME_1_0_ARCHITECTURE.md) |
| Birth certificate | [`runtime_release_certificate.md`](./runtime_release_certificate.md) |
| Program closure (historical endpoint) | [`OBS_3G2_D_PHASE5_RUNTIME_CLOSURE_REPORT.md`](../development/archive/runtime/OBS-3G2-D/OBS_3G2_D_PHASE5_RUNTIME_CLOSURE_REPORT.md) |
| Kernel ABI (R-series) | [`RUNTIME_SPECIFICATION.md`](./RUNTIME_SPECIFICATION.md) (Tier 1 — kernel scope) |
| Construction archaeology | `docs/development/archive/runtime/` |
