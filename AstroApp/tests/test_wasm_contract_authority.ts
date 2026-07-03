/**
 * Transport purity — WASM must not patch params; cosmology via host engine (Phase 10.9D).
 * Run: npm run test:wasm-contract (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

process.env.EXPO_PUBLIC_RUNTIME_MODE = "wasm";

import {
  executeWasmQuery,
  instantiateWasmEngine,
} from "../src/engine/wasmEngineCore";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const WASM_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasm/engine.wasm");

const GOLDEN_DEFAULT_T = 631_152_000;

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

async function resolveWasmAtPath(
  op: string,
  params: Record<string, unknown> = {},
): Promise<string> {
  const instance = await loadWasmInstance();
  return executeWasmQuery(instance, JSON.stringify({ op, params }));
}

async function testEmptyParamsNotPatchedInJs(): Promise<void> {
  const params: Record<string, unknown> = {};
  const paramsBefore = JSON.stringify(params);
  await resolveWasmAtPath("cosmology.live", params);
  assert(JSON.stringify(params) === paramsBefore, "JS must not mutate params before WASM resolve");
  assert(!("t" in params), "JS must not inject default t");
}

async function testExplicitTResolves(): Promise<void> {
  const raw = await resolveWasmAtPath("cosmology.live", { t: GOLDEN_DEFAULT_T });
  const envelope = JSON.parse(raw) as { status: string };
  assert(envelope.status === "ok", "explicit t must resolve via host engine");
}

async function main(): Promise<void> {
  assert(fs.existsSync(WASM_PATH), `missing staged WASM: ${WASM_PATH}`);
  console.log("WASM transport purity tests...\n");

  await testEmptyParamsNotPatchedInJs();
  console.log("  ok empty params not patched in JS");

  await testExplicitTResolves();
  console.log("  ok explicit t → host engine");

  console.log("\nWASM_CONTRACT_AUTHORITY_OK");
}

main().catch((error) => {
  console.error("\nWASM transport purity FAILED:", error);
  process.exit(1);
});
