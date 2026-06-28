import type { CosmicStateResponse } from "@/types/cosmic";
import type { FieldMetadataRegistryResponse } from "@/types/fieldMetadata";
import type { CosmologyLiveResponse } from "@/types/cosmologyLive";
import type { ValidationSnapshotResponse } from "@/types/validation";

import { apiGet, getApiBaseUrl, getCosmologyLive } from "@/engine/facade";

export { getApiBaseUrl };

export async function fetchCosmicState(t?: number): Promise<CosmicStateResponse> {
  return apiGet<CosmicStateResponse>("cosmology.state", t === undefined ? {} : { t });
}

/** Phase 17B — COSMOLOGY UI pipeline (View Model only). */
export async function fetchCosmologyLive(t?: number): Promise<CosmologyLiveResponse> {
  return getCosmologyLive(t);
}

/** Phase 17F — static field metadata registry (presentation only). */
export async function fetchFieldMetadataRegistry(): Promise<FieldMetadataRegistryResponse> {
  return apiGet<FieldMetadataRegistryResponse>("cosmology.metadata.fields");
}

export async function fetchValidationSnapshot(
  snapshotId: string,
): Promise<ValidationSnapshotResponse> {
  return apiGet<ValidationSnapshotResponse>("validation.snapshot", { snapshot_id: snapshotId });
}
