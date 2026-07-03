# AstroApp V1 Runtime Modules (Archived)

**Crystallization Phase 01** — removed from the active Oracle runtime path.

These modules implemented Installer Pipeline V1 certification gates:
- `installRoot.ts` — Program Files + install_manifest.json
- `validateInstallation.ts` — FPR + entry bundle validation
- `bootstrapTrace.ts` — startup trace with install assumptions
- `installerBoot.ts` — declarative V1 boot spec

Installer Pipeline V2 will reintroduce distribution-layer equivalents outside
the Aevara runtime chain.

Active runtime retains only `AstroApp/src/runtime/runtimeDeterminismError.ts`
for WASM load path errors.
