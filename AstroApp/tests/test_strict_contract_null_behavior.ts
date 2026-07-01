/**
 * WASM certification replay — uncertified keys remain unresolved.
 * Run: npm run test:strict-contract (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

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

async function resolvePayload(payload: Record<string, unknown>): Promise<{
  status: string;
  error?: string;
}> {
  const instance = await loadWasmInstance();
  const raw = executeWasmQuery(instance, JSON.stringify(payload));
  return JSON.parse(raw) as { status: string; error?: string };
}

async function testUncertifiedKeyIsUnresolved(): Promise<void> {
  const envelope = await resolvePayload({
    op: "cosmology.live",
    params: { t: GOLDEN_DEFAULT_T + 1 },
  });
  assert(envelope.status === "error", "uncertified t must error");
  assert(envelope.error === "UNRESOLVED_CONTRACT_STATE", "must be UNRESOLVED_CONTRACT_STATE");
  const details = (envelope as { error_details?: { reason_code?: string; op?: string } }).error_details;
  assert(details?.reason_code === "golden_key_miss", "must include reason_code");
  assert(details?.op === "cosmology.live", "must include op in error_details");
}

async function testCertifiedEmptyParamsResolve(): Promise<void> {
  const envelope = await resolvePayload({ op: "cosmology.live", params: {} });
  assert(envelope.status === "ok", "certified empty cosmology.live must resolve");
}

async function testExplicitTResolves(): Promise<void> {
  const envelope = await resolvePayload({
    op: "cosmology.live",
    params: { t: GOLDEN_DEFAULT_T },
  });
  assert(envelope.status === "ok", "explicit certified t must resolve");
}

async function testUncertifiedNavigateIsUnresolved(): Promise<void> {
  const envelope = await resolvePayload({
    op: "calendar.navigate.month",
    params: { zodiac_window_index: 99999, direction: 1 },
  });
  assert(envelope.status === "error", "uncertified navigate must fail");
  assert(envelope.error === "UNRESOLVED_CONTRACT_STATE", "no golden → unresolved");
}

async function main(): Promise<void> {
  assert(fs.existsSync(WASM_PATH), `missing staged WASM: ${WASM_PATH}`);
  console.log("WASM certification replay tests...\n");

  await testUncertifiedKeyIsUnresolved();
  console.log("  ok uncertified t → UNRESOLVED_CONTRACT_STATE");

  await testCertifiedEmptyParamsResolve();
  console.log("  ok certified cosmology.live {} resolves");

  await testExplicitTResolves();
  console.log("  ok explicit certified t resolves");

  await testUncertifiedNavigateIsUnresolved();
  console.log("  ok uncertified navigate → unresolved");

  console.log("\nSTRICT_CONTRACT_NULL_OK");
}

main().catch((error) => {
  console.error("\nStrict contract null FAILED:", error);
  process.exit(1);
});
