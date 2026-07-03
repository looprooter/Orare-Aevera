/**
 * Phase 10.9G — Locked Aevaran temporal state verification at runtime.
 * Strict failure mode: no silent fallback when installer binding is violated.
 */

import aevaraStateDoc from "@/assets/aevara_state.json";
import wasmManifest from "@/assets/wasmManifest.json";
import { isWasmRuntime } from "@/config/runtimeMode";

export const AEAVARAN_LOCK_ERROR = "AEAVARAN_LOCK_STATE";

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

export class AevaranLockError extends Error {
  readonly code = AEAVARAN_LOCK_ERROR;

  constructor(message: string) {
    super(message);
    this.name = "AevaranLockError";
  }
}

let verified = false;

export function getAevaraState(): AevaraState {
  return aevaraStateDoc as AevaraState;
}

/** Verify bundled WASM manifest and contract identity against locked temporal state. */
export function verifyAevaranLockState(): void {
  if (!isWasmRuntime()) {
    return;
  }
  if (verified) {
    return;
  }

  const state = getAevaraState();
  if (state.schema !== "orae-aevara-state/v1") {
    throw new AevaranLockError(`invalid aevara state schema: ${state.schema}`);
  }

  if (state.utc_policy_signature !== "orae_host_utc_unix_ms+engine_time.rs:v1") {
    throw new AevaranLockError("utc policy signature mismatch — temporal authority drift");
  }

  if (wasmManifest.wasm_engine_sha256 !== state.wasm_sha256) {
    throw new AevaranLockError(
      "WASM SHA lock mismatch — installer temporal binding violated",
    );
  }

  if (wasmManifest.contract_version !== state.engine_contract_version) {
    throw new AevaranLockError(
      `contract version mismatch: manifest=${wasmManifest.contract_version} state=${state.engine_contract_version}`,
    );
  }

  verified = true;
}

/** Test hook — reset one-shot verification guard. */
export function resetAevaranLockVerificationForTests(): void {
  verified = false;
}
