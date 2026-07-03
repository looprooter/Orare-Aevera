/**
 * Aevara state accessor — read-only UAEC bundle access.
 */

import aevaraStateBundled from "@/assets/aevara_state.json";
import type { AevaraState } from "@/engine/aevaraState";
import { getCachedEngineArtifacts, resolveEngineArtifacts } from "@/engine/resolveEngineArtifacts";

/** Resolve UAEC bundle if needed, then return aevara_state. */
export async function getAevaraState(): Promise<AevaraState> {
  const cached = getCachedEngineArtifacts();
  if (cached) {
    return cached.aevaraState;
  }
  const artifacts = await resolveEngineArtifacts();
  return artifacts.aevaraState;
}

/** Read aevara_state from UAEC bundle (cache first, then Metro bundle). */
export function getAevaraStateSync(): AevaraState {
  return (getCachedEngineArtifacts()?.aevaraState ?? aevaraStateBundled) as AevaraState;
}
