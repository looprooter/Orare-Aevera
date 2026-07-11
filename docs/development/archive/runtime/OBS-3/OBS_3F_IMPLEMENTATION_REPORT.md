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
# OBS-3F â€” Runtime Certification Closure & Hardening

**Phase:** OBS-3F  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Status:** Complete

## Objective

Convert the completed OBS-3 chain from a technically certified architecture into a **maintainable certified subsystem** â€” observable, auditable, recoverable, and protected against regression.

## Deliverables

### 1. Certification artifact registry

`dist/runtime_certification/` written by `npm run certify-runtime`:

- `certification_manifest.json`
- `runtime_bundle_id`
- `bundle_manifest.sha256`
- `pyodide_runtime_provenance.json`
- `determinism_vectors/calendar.snapshot.json`
- `determinism_vectors/cosmology.state.json`
- `dependency_audit.json`
- `certification_report.json`

### 2. Certified runtime identity

`CertifiedRuntimeIdentity` in `RuntimeCertification.ts` â€” schema `orae-certified-runtime-identity/v1`.

### 3. Runtime attestation integration

Bootstrap flow after OBS-3F:

```
bootstrap() â†’ verify() â†’ recordRuntimeAttestation() â†’ initialize()
```

`getRuntimeAttestation()` returns infrastructure-only attestation (not exported via `public.ts`).

### 4. Single certification command

| Command | Location |
|---------|----------|
| `npm run certify-runtime` | `AstroApp/` |
| `poetry run python scripts/certify_runtime.py` | repo root |

Runs OBS-3DF + OBS-3E + determinism + dependency closure + regression suites.

### 5. Frozen determinism vectors

`certification_vectors/epoch_631152000/` â€” reference outputs at atomic `t = 631152000`.

Update baseline: `npm run certify-runtime -- --update-vectors`

### 6. Documentation

Extended [RUNTIME_1_0_CERTIFICATION.md](../runtime/RUNTIME_1_0_CERTIFICATION.md) with OBS-3 chain (Part 6).

### 7. Developer mode boundary

Documented in RUNTIME_1_0_CERTIFICATION.md â€” certified forbidden vs development allowed paths.

### 8. Performance baseline

Recorded in certification registry on each gate run.

## Files added / modified

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/RuntimeCertification.ts` | **New** â€” identity, attestation, registry, vectors |
| `AstroApp/src/runtime/bootstrap/RuntimeBootstrap.ts` | Attestation after verify |
| `AstroApp/src/runtime/bootstrap/index.ts` | Export certification types |
| `AstroApp/tests/certify_runtime.ts` | **New** â€” unified gate |
| `AstroApp/tests/test_runtime_certification_closure.ts` | **New** â€” attestation tests |
| `scripts/certify_runtime.py` | **New** â€” Poetry entrypoint |
| `AstroApp/package.json` | `certify-runtime` script |
| `certification_vectors/epoch_631152000/` | **New** â€” frozen vectors |
| `docs/runtime/RUNTIME_1_0_CERTIFICATION.md` | Part 6 OBS-3 chain |

## Completion criteria

| Criterion | Status |
|-----------|--------|
| Single certification command | âœ“ |
| Runtime identity artifact | âœ“ |
| Certification report auto-generated | âœ“ |
| Determinism vectors frozen | âœ“ |
| Runtime 1.0 documentation consolidated | âœ“ |
| Certified/development boundary documented | âœ“ |
| Performance baseline recorded | âœ“ |
| OBS-3E suites unchanged | âœ“ |

## Guiding principle

OBS-3E proved **independence**. OBS-3F makes that proof **durable**.

```
OBS-3C â†’ â€¦ â†’ OBS-3E â†’ OBS-3F â†’ Runtime 1.0 Certified + Hardened
```

The Runtime layer is now a stable foundation for AstroApp, Oracle, and Aevara interpretation layers.
