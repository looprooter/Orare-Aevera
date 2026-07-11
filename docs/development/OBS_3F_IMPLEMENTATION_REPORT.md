# OBS-3F — Runtime Certification Closure & Hardening

**Phase:** OBS-3F  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Status:** Complete

## Objective

Convert the completed OBS-3 chain from a technically certified architecture into a **maintainable certified subsystem** — observable, auditable, recoverable, and protected against regression.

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

`CertifiedRuntimeIdentity` in `RuntimeCertification.ts` — schema `orae-certified-runtime-identity/v1`.

### 3. Runtime attestation integration

Bootstrap flow after OBS-3F:

```
bootstrap() → verify() → recordRuntimeAttestation() → initialize()
```

`getRuntimeAttestation()` returns infrastructure-only attestation (not exported via `public.ts`).

### 4. Single certification command

| Command | Location |
|---------|----------|
| `npm run certify-runtime` | `AstroApp/` |
| `poetry run python scripts/certify_runtime.py` | repo root |

Runs OBS-3DF + OBS-3E + determinism + dependency closure + regression suites.

### 5. Frozen determinism vectors

`certification_vectors/epoch_631152000/` — reference outputs at atomic `t = 631152000`.

Update baseline: `npm run certify-runtime -- --update-vectors`

### 6. Documentation

Extended [RUNTIME_1_0_CERTIFICATION.md](../runtime/RUNTIME_1_0_CERTIFICATION.md) with OBS-3 chain (Part 6).

### 7. Developer mode boundary

Documented in RUNTIME_1_0_CERTIFICATION.md — certified forbidden vs development allowed paths.

### 8. Performance baseline

Recorded in certification registry on each gate run.

## Files added / modified

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/RuntimeCertification.ts` | **New** — identity, attestation, registry, vectors |
| `AstroApp/src/runtime/bootstrap/RuntimeBootstrap.ts` | Attestation after verify |
| `AstroApp/src/runtime/bootstrap/index.ts` | Export certification types |
| `AstroApp/tests/certify_runtime.ts` | **New** — unified gate |
| `AstroApp/tests/test_runtime_certification_closure.ts` | **New** — attestation tests |
| `scripts/certify_runtime.py` | **New** — Poetry entrypoint |
| `AstroApp/package.json` | `certify-runtime` script |
| `certification_vectors/epoch_631152000/` | **New** — frozen vectors |
| `docs/runtime/RUNTIME_1_0_CERTIFICATION.md` | Part 6 OBS-3 chain |

## Completion criteria

| Criterion | Status |
|-----------|--------|
| Single certification command | ✓ |
| Runtime identity artifact | ✓ |
| Certification report auto-generated | ✓ |
| Determinism vectors frozen | ✓ |
| Runtime 1.0 documentation consolidated | ✓ |
| Certified/development boundary documented | ✓ |
| Performance baseline recorded | ✓ |
| OBS-3E suites unchanged | ✓ |

## Guiding principle

OBS-3E proved **independence**. OBS-3F makes that proof **durable**.

```
OBS-3C → … → OBS-3E → OBS-3F → Runtime 1.0 Certified + Hardened
```

The Runtime layer is now a stable foundation for AstroApp, Oracle, and Aevara interpretation layers.
