/**
 * Contract versioning scaffolding tests (Option C — inert metadata only).
 * Run: npm run test:contract-versioning (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

process.env.EXPO_PUBLIC_RUNTIME_MODE = "wasm";

import { isContractCompatible } from "../src/engine/wasmEngineVersion";
import { executeWasmQuery, instantiateWasmEngine } from "../src/engine/wasmEngineCore";
import { parseContractEnvelope, validateContractOutput } from "../src/shared/contractValidator";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const WASM_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasm/engine.wasm");

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function loadWasmInstance() {
  const bytes = await fs.promises.readFile(WASM_PATH);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  return instantiateWasmEngine(buffer);
}

async function resolveAtPath(payload: Record<string, unknown>): Promise<string> {
  const instance = await loadWasmInstance();
  return executeWasmQuery(instance, JSON.stringify(payload));
}

async function testHealthResolves(): Promise<void> {
  const raw = await resolveAtPath({ op: "health", params: {} });
  const envelope = parseContractEnvelope(raw);
  validateContractOutput(envelope);
  assert(envelope.status === "ok", "health must resolve via certification replay");
}

async function testCompatibilityGateIsPermissive(): Promise<void> {
  assert(isContractCompatible("9.9.9"), "isContractCompatible is permissive for now");
}

async function main(): Promise<void> {
  assert(fs.existsSync(WASM_PATH), `missing staged WASM: ${WASM_PATH}`);
  console.log("Contract versioning tests (Option C prep)...\n");

  await testHealthResolves();
  console.log("  ok health resolves via WASM transport");

  await testCompatibilityGateIsPermissive();
  console.log("  ok compatibility gate permissive");

  console.log("\nCONTRACT_VERSIONING_OK");
}

main().catch((error) => {
  console.error("\nContract versioning FAILED:", error);
  process.exit(1);
});
