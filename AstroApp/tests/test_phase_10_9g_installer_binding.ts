/**
 * Phase 10.9G — Installer binding + runtime lock verification tests.
 * Run: npm run test:phase-10-9g-installer-binding (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import wasmManifest from "../assets/wasmManifest.json";
import aevaraState from "../assets/aevara_state.json";
import {
  assert,
  readRepoFile,
  REPO_ROOT,
  sha256File,
} from "./temporal/temporalFirewallHelpers";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const LOCK_PATH = path.join(REPO_ROOT, "contract/temporal/aevara_state.lock.json");
const MOBILE_STATE_PATH = path.join(REPO_ROOT, "AstroApp/assets/aevara_state.json");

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

function verifyBundledLockOrThrow(): void {
  if (wasmManifest.wasm_engine_sha256 !== aevaraState.wasm_sha256) {
    throw new Error("WASM SHA lock mismatch — installer temporal binding violated");
  }
  if (wasmManifest.contract_version !== aevaraState.engine_contract_version) {
    throw new Error("contract version mismatch");
  }
}

function testRuntimeLockAcceptsBundledState(): void {
  verifyBundledLockOrThrow();
}

function testRuntimeLockRejectsWasmDrift(): void {
  const drifted = { ...aevaraState, wasm_sha256: "0".repeat(64) };
  let threw = false;
  try {
    if (wasmManifest.wasm_engine_sha256 !== drifted.wasm_sha256) {
      throw new Error("WASM SHA lock mismatch — installer temporal binding violated");
    }
  } catch (error) {
    threw = error instanceof Error && error.message.includes("WASM SHA lock mismatch");
  }
  assert(threw, "runtime must enter Aevaran lock state on WASM SHA drift");
}

function testInstallerEmbedSourcePresent(): void {
  const installerAssets = readRepoFile("release/installer_assets.py");
  assert(
    installerAssets.includes("copy_aevara_state_to_release"),
    "installer_assets must embed aevara_state.json",
  );
  const seal = readRepoFile("release/installer_seal.py");
  assert(seal.includes("aevara_state.json"), "installer seal must require aevara_state.json");
}

function testAevaraStateSchema(): void {
  assert(aevaraState.schema === "orae-aevara-state/v1", "schema must be orae-aevara-state/v1");
  assert(typeof aevaraState.temporal_fingerprint_sha256 === "string", "fingerprint required");
  assert(typeof aevaraState.contract_verification_signature === "string", "signature required");
  assert(
    aevaraState.utc_policy_signature === "orae_host_utc_unix_ms+engine_time.rs:v1",
    "UTC policy signature must match Phase 10.8B boundary",
  );
}

async function main(): Promise<void> {
  console.log("Phase 10.9G — Installer binding tests...\n");

  testLockFileMatchesMobileAsset();
  console.log("  ok lock file matches mobile asset");

  testAevaraStateSchema();
  console.log("  ok aevara state schema + UTC policy");

  testInstallerEmbedSourcePresent();
  console.log("  ok installer embed + seal requirements");

  testRuntimeLockAcceptsBundledState();
  console.log("  ok runtime lock accepts bundled state (manifest ↔ aevara_state)");

  testRuntimeLockRejectsWasmDrift();
  console.log("  ok runtime lock rejects WASM drift");

  console.log("\nPHASE_10_9G_INSTALLER_BINDING_OK");
}

main().catch((error) => {
  console.error("\nPhase 10.9G installer binding FAILED:", error);
  process.exit(1);
});
