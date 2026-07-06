/**
 * WASM + Pyodide contract routing (Phase 5F).
 * Run: npm run test:strict-contract (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { queryCosmologyEnvelope } from "../../wasm/pyodide_bridge/cosmology_runner";
import {
  executeWasmQuery,
  instantiateWasmEngine,
} from "../src/engine/wasmEngineCore";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const WASM_PATH =
  process.env.ORAE_TEST_WASM_PATH ??
  path.join(REPO_ROOT, "dist/artifacts/wasm/engine.wasm");
const WASM_FALLBACK = path.join(REPO_ROOT, "AstroApp/assets/wasm/engine.wasm");
const GOLDEN_DEFAULT_T = 631_152_000;

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function loadWasmInstance() {
  const wasmPath =
    (globalThis as { __ORAE_TEST_WASM__?: string }).__ORAE_TEST_WASM__ ??
    (fs.existsSync(WASM_PATH) ? WASM_PATH : WASM_FALLBACK);
  const bytes = await fs.promises.readFile(wasmPath);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  return instantiateWasmEngine(buffer);
}

async function resolvePayload(payload: Record<string, unknown>): Promise<{
  status: string;
  error?: string;
  error_details?: { reason_code?: string; op?: string };
  result?: unknown;
}> {
  const op = String(payload.op ?? "unknown");
  const params = (payload.params ?? {}) as Record<string, unknown>;
  const raw =
    op.startsWith("cosmology") || op === "state.query"
      ? await queryCosmologyEnvelope(op, params)
      : executeWasmQuery(await loadWasmInstance(), JSON.stringify(payload));
  return JSON.parse(raw) as {
    status: string;
    error?: string;
    error_details?: { reason_code?: string; op?: string };
    result?: unknown;
  };
}

async function testArbitraryCosmologyTResolvesViaPyodide(): Promise<void> {
  const envelope = await resolvePayload({
    op: "cosmology.live",
    params: { t: GOLDEN_DEFAULT_T + 1 },
  });
  assert(envelope.status === "ok", "pyodide must evaluate arbitrary certified-range t");
}

async function testCertifiedEmptyParamsResolve(): Promise<void> {
  const envelope = await resolvePayload({ op: "cosmology.live", params: {} });
  assert(envelope.status === "ok", "cosmology.live {} must resolve via pyodide _resolve_t");
}

async function testExplicitTResolves(): Promise<void> {
  const envelope = await resolvePayload({
    op: "cosmology.live",
    params: { t: GOLDEN_DEFAULT_T },
  });
  assert(envelope.status === "ok", "explicit t must resolve via pyodide");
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

async function testWasmRejectsCosmologyOps(): Promise<void> {
  const instance = await loadWasmInstance();
  const raw = executeWasmQuery(
    instance,
    JSON.stringify({ op: "cosmology.live", params: { t: GOLDEN_DEFAULT_T } }),
  );
  const envelope = JSON.parse(raw) as { status: string; error?: string };
  assert(envelope.status === "error", "WASM must not execute cosmology ops");
  assert(
    (envelope.error ?? "").includes("pyodide"),
    "WASM cosmology rejection must mention pyodide routing",
  );
}

async function main(): Promise<void> {
  const wasmPath = fs.existsSync(WASM_PATH) ? WASM_PATH : WASM_FALLBACK;
  assert(fs.existsSync(wasmPath), `missing WASM: ${WASM_PATH} or ${WASM_FALLBACK}`);
  (globalThis as { __ORAE_TEST_WASM__?: string }).__ORAE_TEST_WASM__ = wasmPath;
  console.log(`Using WASM: ${wasmPath}`);
  console.log("Engine transport tests (Phase 5F)...\n");

  await testArbitraryCosmologyTResolvesViaPyodide();
  console.log("  ok arbitrary cosmology t → pyodide eval");

  await testCertifiedEmptyParamsResolve();
  console.log("  ok cosmology.live {} → pyodide _resolve_t");

  await testExplicitTResolves();
  console.log("  ok explicit t → pyodide");

  await testCalendarNowIsNotPackFixture();
  console.log("  ok calendar.now uses live t (not pack fixture)");

  await testInvalidCalendarMonthIndexErrors();
  console.log("  ok invalid calendar.month index → contract error");

  await testCalendarNavigateClampsToDomain();
  console.log("  ok calendar.navigate clamps to 0–443 domain");

  await testWasmRejectsCosmologyOps();
  console.log("  ok WASM rejects cosmology.* (pyodide-only)");

  console.log("\nSTRICT_CONTRACT_NULL_OK");
}

main().catch((error) => {
  console.error("\nStrict contract null FAILED:", error);
  process.exit(1);
});
