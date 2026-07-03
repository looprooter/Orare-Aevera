/**
 * Crystallization Phase 01 — minimal bundled integrity (build-generated assets only).
 *
 * Runtime checks aevara_state.json ↔ wasmManifest.json alignment.
 * Mismatches warn only — they do not block Oracle execution.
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

export type AevaranLockStatus = {
  ok: boolean;
  warnings: string[];
};

let checked = false;

export function getAevaraState(): AevaraState {
  return aevaraStateDoc as AevaraState;
}

/** Non-blocking integrity check — bundled manifest vs build-generated state lock. */
export function checkAevaranLockState(): AevaranLockStatus {
  const warnings: string[] = [];
  if (!isWasmRuntime()) {
    return { ok: true, warnings };
  }

  const state = getAevaraState();
  if (state.schema !== "orae-aevara-state/v1") {
    warnings.push(`unexpected aevara state schema: ${state.schema}`);
  }

  if (state.utc_policy_signature !== "orae_host_utc_unix_ms+engine_time.rs:v1") {
    warnings.push("utc policy signature mismatch — temporal authority drift");
  }

  if (wasmManifest.wasm_engine_sha256 !== state.wasm_sha256) {
    warnings.push(
      `wasmManifest SHA (${wasmManifest.wasm_engine_sha256}) != aevara_state (${state.wasm_sha256})`,
    );
  }

  if (wasmManifest.contract_version !== state.engine_contract_version) {
    warnings.push(
      `contract version mismatch: manifest=${wasmManifest.contract_version} state=${state.engine_contract_version}`,
    );
  }

  return { ok: warnings.length === 0, warnings };
}

/** Log bundled integrity warnings once per session (does not throw). */
export function verifyAevaranLockState(): void {
  if (!isWasmRuntime() || checked) {
    return;
  }
  checked = true;
  const status = checkAevaranLockState();
  for (const warning of status.warnings) {
    console.warn(`[aevara-state] ${warning}`);
  }
}

/** Test hook — reset one-shot check guard. */
export function resetAevaranLockVerificationForTests(): void {
  checked = false;
}
