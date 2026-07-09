/**
 * Runtime Attestation collector — host-neutral, observational only (Phase R-4C).
 *
 * Evaluates RuntimeKernel truth via projection. Does not probe backends or execute ops.
 */

import { collectRuntimeTruth } from "@/engine/runtime/truth/collectRuntimeTruth";
import { projectRuntimeAttestation } from "@/engine/runtime/truth/projectAttestation";
import { getCachedEngineArtifacts } from "@/engine/resolveEngineArtifacts";

import type { RuntimeAttestation } from "./types";

/** Collect runtime attestation (L0–L3) from canonical kernel truth. */
export async function collectRuntimeAttestation(): Promise<RuntimeAttestation> {
  const { status, health } = await collectRuntimeTruth();
  const cached = getCachedEngineArtifacts();
  return projectRuntimeAttestation(status, health, {
    artifactSource: cached?.source,
  });
}
