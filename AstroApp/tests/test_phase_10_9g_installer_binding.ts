/**
 * Phase 10.9G / Crystallization 01 — bundled state lock verification tests.
 * Run: npm run test:phase-10-9g-installer-binding (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import wasmManifest from "../assets/wasmManifest.json";
import aevaraState from "../assets/aevara_state.json";
import {
  assert,
  REPO_ROOT,
  sha256File,
} from "./temporal/temporalFirewallHelpers";

const LOCK_PATH = path.join(REPO_ROOT, "contract/temporal/aevara_state.lock.json");
const MOBILE_STATE_PATH = path.join(REPO_ROOT, "AstroApp/assets/aevara_state.json");

function checkBundledLockWarnings(
  manifest: typeof wasmManifest,
  state: typeof aevaraState,
): string[] {
  const warnings: string[] = [];
  if (manifest.wasm_engine_sha256 !== state.wasm_sha256) {
    warnings.push("wasmManifest SHA != aevara_state wasm_sha256");
  }
  if (manifest.contract_version !== state.engine_contract_version) {
    warnings.push("contract version mismatch");
  }
  return warnings;
}

function testLockFileMatchesMobileAsset(): void {
  assert(fs.existsSync(LOCK_PATH), `missing lock: ${LOCK_PATH}`);
  assert(fs.existsSync(MOBILE_STATE_PATH), `missing mobile asset: ${MOBILE_STATE_PATH}`);
  const lock = fs.readFileSync(LOCK_PATH, "utf8");
  const mobile = fs.readFileSync(MOBILE_STATE_PATH, "utf8");
  assert(lock === mobile, "aevara_state.lock.json must match AstroApp/assets/aevara_state.json");
  assert(
    sha256File(LOCK_PATH) === sha256File(MOBILE_STATE_PATH),
    "aevara state SHA must match between lock and mobile asset",
  );
}

function testBundledLockAligned(): void {
  const warnings = checkBundledLockWarnings(wasmManifest, aevaraState);
  assert(warnings.length === 0, `expected no warnings, got: ${warnings.join("; ")}`);
}

function testBundledLockWarnsOnWasmDrift(): void {
  const drifted = { ...aevaraState, wasm_sha256: "0".repeat(64) };
  const warnings = checkBundledLockWarnings(wasmManifest, drifted);
  assert(warnings.length > 0, "expected warnings when WASM SHA drifted");
  assert(
    warnings.some((w) => w.includes("wasmManifest SHA")),
    "expected wasmManifest mismatch warning",
  );
}

function testAevaraStateSchema(): void {
  assert(aevaraState.schema === "orae-aevara-state/v1", "schema must be orae-aevara-state/v1");
  assert(typeof aevaraState.temporal_fingerprint_sha256 === "string", "fingerprint required");
  assert(typeof aevaraState.contract_verification_signature === "string", "signature required");
  assert(
    aevaraState.utc_policy_signature === "orae_host_utc_unix_ms+cosmology_transport_constants:v1",
    "UTC policy signature must match Phase 10.8B boundary",
  );
}

async function main(): Promise<void> {
  console.log("Phase 10.9G — Bundled state lock tests (Crystallization 01)...\n");

  testLockFileMatchesMobileAsset();
  console.log("  ok lock file matches mobile asset");

  testAevaraStateSchema();
  console.log("  ok aevara state schema + UTC policy");

  testBundledLockAligned();
  console.log("  ok wasmManifest ↔ aevara_state aligned");

  testBundledLockWarnsOnWasmDrift();
  console.log("  ok drift produces warnings (non-blocking at runtime)");

  console.log("\nPHASE_10_9G_INSTALLER_BINDING_OK");
}

main().catch((error) => {
  console.error("\nPhase 10.9G bundled state lock FAILED:", error);
  process.exit(1);
});
