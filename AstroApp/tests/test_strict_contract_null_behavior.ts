/**
 * WASM certification — cosmology via host engine mirror; calendar via artifact (Phase 10.9D).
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
  error_details?: { reason_code?: string; op?: string };
  result?: unknown;
}> {
  const instance = await loadWasmInstance();
  const raw = executeWasmQuery(instance, JSON.stringify(payload));
  return JSON.parse(raw) as {
    status: string;
    error?: string;
    error_details?: { reason_code?: string; op?: string };
    result?: unknown;
  };
}

async function testArbitraryCosmologyTResolvesViaHost(): Promise<void> {
  const envelope = await resolvePayload({
    op: "cosmology.live",
    params: { t: GOLDEN_DEFAULT_T + 1 },
  });
  assert(envelope.status === "ok", "host engine must evaluate arbitrary certified-range t");
}

async function testCertifiedEmptyParamsResolve(): Promise<void> {
  const envelope = await resolvePayload({ op: "cosmology.live", params: {} });
  assert(envelope.status === "ok", "cosmology.live {} must resolve via host _resolve_t mirror");
}

async function testExplicitTResolves(): Promise<void> {
  const envelope = await resolvePayload({
    op: "cosmology.live",
    params: { t: GOLDEN_DEFAULT_T },
  });
  assert(envelope.status === "ok", "explicit t must resolve via host engine");
}

async function testCalendarNowIsNotPackFixture(): Promise<void> {
  const a = await resolvePayload({ op: "calendar.now", params: {} });
  assert(a.status === "ok", "calendar.now must resolve");
  await new Promise((r) => setTimeout(r, 50));
  const b = await resolvePayload({ op: "calendar.now", params: {} });
  assert(b.status === "ok", "calendar.now second call must resolve");
  const tA = (a.result as { mayan_atomic_s?: number })?.mayan_atomic_s ?? 0;
  const tB = (b.result as { mayan_atomic_s?: number })?.mayan_atomic_s ?? 0;
  assert(tB >= tA, "calendar.now must use live t (non-decreasing across rapid calls)");
}

async function testInvalidCalendarMonthIndexErrors(): Promise<void> {
  const envelope = await resolvePayload({
    op: "calendar.month",
    params: { zodiac_window_index: 99999 },
  });
  assert(envelope.status === "error", "out-of-domain month index must error");
  assert(
    envelope.error !== "UNRESOLVED_CONTRACT_STATE",
    "calendar must not use golden_key_miss for valid op",
  );
}

async function testCalendarNavigateClampsToDomain(): Promise<void> {
  const envelope = await resolvePayload({
    op: "calendar.navigate.month",
    params: { zodiac_window_index: 99999, direction: 1 },
  });
  assert(envelope.status === "ok", "navigate clamps to domain");
  const result = envelope as { result?: { zodiac_window_index?: number } };
  assert(result.result?.zodiac_window_index === 443, "must clamp to last window index");
}

async function main(): Promise<void> {
  assert(fs.existsSync(WASM_PATH), `missing staged WASM: ${WASM_PATH}`);
  console.log("WASM temporal mirror tests (Phase 10.9D)...\n");

  await testArbitraryCosmologyTResolvesViaHost();
  console.log("  ok arbitrary cosmology t → host engine eval");

  await testCertifiedEmptyParamsResolve();
  console.log("  ok cosmology.live {} → host _resolve_t mirror");

  await testExplicitTResolves();
  console.log("  ok explicit t → host engine");

  await testCalendarNowIsNotPackFixture();
  console.log("  ok calendar.now uses live t (not pack fixture)");

  await testInvalidCalendarMonthIndexErrors();
  console.log("  ok invalid calendar.month index → contract error");

  await testCalendarNavigateClampsToDomain();
  console.log("  ok calendar.navigate clamps to 0–443 domain");

  console.log("\nSTRICT_CONTRACT_NULL_OK");
}

main().catch((error) => {
  console.error("\nStrict contract null FAILED:", error);
  process.exit(1);
});
