/**
 * Runtime 1.0 Public ABI — sole supported external Runtime entry point (Phase R-5C).
 *
 * ABI INDEPENDENCE (R-5C.2):
 * The Runtime ABI is defined by exported symbols and documented semantics — not by
 * directory layout or implementation modules. Internal modules may be reorganized
 * without affecting consumers as long as this barrel and its contracts remain stable.
 *
 * ABI RULE (R-5C.3):
 * The Runtime ABI exposes behavior, never implementation ownership.
 * Dispatcher, registry, backend organization, and file structure may change.
 * Runtime behavior and API semantics may not.
 *
 * Stability tiers (R-5C.9):
 * - Tier 1 (this barrel): public ABI — semver-stable across Runtime 1.x
 * - Tier 2: runtime internals (dispatcher, registry, backends)
 * - Tier 3: private substrate (WASM/Pyodide caches, artifact resolution)
 * - Tier 4: test harness (`resetRuntimeKernelForTests`, `RuntimeKernelCore`) — not exported here
 *
 * Node certification tests must use RuntimeKernelCore injection — the production
 * singleton path requires the React Native runtime context.
 */

// ── Execution ────────────────────────────────────────────────────────────────
// RuntimeKernel.executeQuery(op, params?) → raw contract envelope JSON
// RuntimeKernel.initialize / shutdown / reset → explicit lifecycle
// RuntimeKernel.status() → synchronous structural truth (see semantic contract below)
// RuntimeKernel.health() → asynchronous operational truth (see semantic contract below)

export {
  RuntimeKernel,
  createRuntimeKernel,
  getRuntimeKernel,
} from "./kernel";
export type { RuntimeKernelOptions } from "./kernel";

// ── Observation ──────────────────────────────────────────────────────────────
// collectRuntimeTruth() → passive projection of kernel status + health only

export { collectRuntimeTruth } from "./truth";
export type { RuntimeTruthSnapshot } from "./truth";

export { collectRuntimeAttestation } from "@/engine/attestation/runtimeAttestation";

// ── Types ───────────────────────────────────────────────────────────────────

export type { RuntimeState } from "./kernel/RuntimeState";
export type {
  RuntimeHealth,
  RuntimeHealthStatus,
  RuntimeStatus,
} from "./kernel/RuntimeStatus";

// ── Projection helpers (pure — no lifecycle or execute side effects) ─────────

export {
  projectRuntimeAttestation,
  projectCapabilities,
  projectEngineReady,
  projectOracleExecuting,
  projectUaecHealth,
  projectContractHealthEnvelope,
} from "./truth";
export type { ProjectAttestationOptions } from "./truth";

// ── Backend contract types (identity only — not implementations) ─────────────

export type {
  BackendAdapter,
  BackendId,
  BackendHealth,
  BackendHealthStatus,
  BackendLocalState,
  BackendStatusSnapshot,
  BackendExecuteRequest,
} from "./backends/types";

/**
 * Tier 1 semantic contracts (R-5C.4) — frozen by R-3 execution + R-4 observation:
 *
 * getRuntimeKernel().status():
 *   - synchronous
 *   - deterministic snapshot of kernel + backend structural state
 *   - side-effect free
 *   - never initializes runtime or backends
 *
 * getRuntimeKernel().health():
 *   - asynchronous
 *   - passive aggregation of kernel + backend health
 *   - never probes backends beyond their health() contract
 *   - derived solely from RuntimeKernel truth sources
 *
 * collectRuntimeTruth():
 *   - projection only (status + health)
 *   - passive / lifecycle-neutral
 *   - never initializes runtime
 *
 * project*(...):
 *   - pure deterministic translators
 *   - no execute, initialize, or probe side effects
 */
