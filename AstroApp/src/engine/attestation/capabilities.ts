/**
 * Capability tiers — C-A (artifact Oracle) vs C-B (host Oracle).
 *
 * Browser satisfies C-A. Host environments may additionally satisfy C-B.
 */

/** C-A — Aevaran Engine artifact Oracle (WASM-native calendar ops). */
export const CAPABILITY_TIER_A = {
  "calendar.now": { op: "calendar.now", params: {} },
  "calendar.ast": { op: "calendar.ast", params: { t: 0 } },
} as const;

/** C-B — Host Oracle (cosmology, health via host bridge). */
export const CAPABILITY_TIER_B = {
  health: { op: "health", params: {} },
  "cosmology.live": { op: "cosmology.live", params: {} },
} as const;

/** L2 Oracle execution proof — host-neutral minimum operation. */
export const ORACLE_EXECUTION_PROBE = CAPABILITY_TIER_A["calendar.now"];

export const HOST_UNAVAILABLE_MESSAGE = "host engine unavailable";
