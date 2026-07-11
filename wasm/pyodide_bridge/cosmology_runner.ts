/**
 * Pyodide-backed COSMOLOGY execution — delegates to canonical substrate (OBS-2).
 */

import { getCosmologySubstrate } from "./substrate";
import { type CosmicState } from "./types";

/** Raw compute_state(t) — CosmologyAPI.compute. */
export async function computeCosmology(t: number): Promise<CosmicState> {
  const envelope = await getCosmologySubstrate().execute("cosmology.state", { t });
  const parsed = JSON.parse(envelope) as {
    ok: boolean;
    result?: CosmicState;
    error?: string;
  };
  if (!parsed.ok || !parsed.result) {
    throw new Error(parsed.error ?? "cosmology.state failed");
  }
  return parsed.result;
}

/** Contract envelope for cosmology.* operations. */
export async function queryCosmologyEnvelope(
  op: string,
  params: Record<string, unknown> = {},
): Promise<string> {
  return getCosmologySubstrate().execute(op, params);
}
