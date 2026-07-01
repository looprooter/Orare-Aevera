/**
 * Mobile WASM parity tests (Phase 25.C5).
 * Run: npm run test:wasm (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

process.env.EXPO_PUBLIC_RUNTIME_MODE = "wasm";

import {
  getOfflineViolationMessage,
  installOfflineFetchGuard,
  uninstallOfflineFetchGuardForTests,
} from "../src/engine/offlineGuardCore";
import {
  executeWasmQuery,
  instantiateWasmEngine,
} from "../src/engine/wasmEngineCore";
import { parseContractEnvelope, validateContractOutput } from "../src/shared/contractValidator";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const WASM_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasm/engine.wasm");
const GOLDEN_PATH = path.join(REPO_ROOT, "wasm/golden/canonical_outputs.json");
const MANIFEST_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasmManifest.json");

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function callWasmAtPath(input: string): Promise<string> {
  const bytes = await fs.promises.readFile(WASM_PATH);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  const instance = await instantiateWasmEngine(buffer);
  return executeWasmQuery(instance, input);
}

async function testWasmLoads(): Promise<void> {
  assert(fs.existsSync(WASM_PATH), `missing staged WASM: ${WASM_PATH}`);
  const raw = await callWasmAtPath(JSON.stringify({ op: "health", params: {} }));
  const envelope = parseContractEnvelope(raw);
  validateContractOutput(envelope);
  assert(envelope.status === "ok", "health status must be ok");
  assert(envelope.metadata.deterministic_flag === true, "deterministic_flag");
}

async function testParityGoldenKeys(): Promise<void> {
  const golden = JSON.parse(fs.readFileSync(GOLDEN_PATH, "utf8")) as Record<string, string>;

  for (const [key, expected] of Object.entries(golden)) {
    const raw = await callWasmAtPath(key);
    validateContractOutput(parseContractEnvelope(raw));
    assert(raw === expected, `golden key mismatch: ${key.slice(0, 48)}...`);
  }
}

async function testOfflineGuardBlocksRemoteFetch(): Promise<void> {
  installOfflineFetchGuard();
  let blocked = false;
  try {
    await fetch("http://127.0.0.1:8000/health");
  } catch (error) {
    blocked =
      error instanceof Error &&
      error.message.includes(getOfflineViolationMessage());
  } finally {
    uninstallOfflineFetchGuardForTests();
  }
  assert(blocked, "offline guard must block remote fetch in wasm mode");
}

async function testOfflineGuardAllowsEmbeddedAssetFetch(): Promise<void> {
  installOfflineFetchGuard();
  let blocked = false;
  try {
    await fetch("https://tauri.localhost/assets/wasm/engine.wasm");
  } catch (error) {
    blocked =
      error instanceof Error &&
      error.message.includes(getOfflineViolationMessage());
  } finally {
    uninstallOfflineFetchGuardForTests();
  }
  assert(!blocked, "offline guard must allow same-shell WASM asset fetch");
}

async function testManifest(): Promise<void> {
  assert(fs.existsSync(MANIFEST_PATH), "wasmManifest.json missing — run stage_mobile_wasm.py");
  const manifest = JSON.parse(fs.readFileSync(MANIFEST_PATH, "utf8"));
  assert(manifest.contract_version === "v1", "manifest contract_version");
  assert(typeof manifest.wasm_engine_sha256 === "string", "manifest hash");
  assert(Array.isArray(manifest.golden_lookup_keys) && manifest.golden_lookup_keys.length >= 8, "golden_lookup_keys");
}

async function main(): Promise<void> {
  console.log("Mobile WASM parity tests (C5)...\n");
  await testManifest();
  console.log("  ok manifest");
  await testWasmLoads();
  console.log("  ok wasm load + health");
  await testParityGoldenKeys();
  console.log(`  ok parity (${Object.keys(JSON.parse(fs.readFileSync(GOLDEN_PATH, "utf8"))).length} golden keys)`);
  await testOfflineGuardBlocksRemoteFetch();
  console.log("  ok offline fetch guard blocks remote");
  await testOfflineGuardAllowsEmbeddedAssetFetch();
  console.log("  ok offline fetch guard allows embedded assets");
  console.log("\nMOBILE_WASM_PARITY_OK");
}

main().catch((error) => {
  console.error("\nMobile WASM parity FAILED:", error);
  process.exit(1);
});
