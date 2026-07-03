/**
 * Aevara state — pure build contract (no resolver or runtime dependencies).
 */

export type AevaraState = {
  schema: string;
  temporal_fingerprint_sha256: string;
  wasm_sha256: string;
  contract_hash: string;
  calendar_model_id: string;
  cosmology_version: string;
  artifact_pack_version: string;
  e2e_test_vector_hash: string;
  utc_policy_signature: string;
  engine_contract_version: string;
  contract_verification_signature: string;
  certified_at?: string;
};
