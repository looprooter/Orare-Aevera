/**
 * Contract parity — UI wire requests must resolve via WASM golden replay.
 * Run: npm run test:contract-parity (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  executeWasmQuery,
  instantiateWasmEngine,
} from "../src/engine/wasmEngineCore";
import { parseContractEnvelope } from "../src/shared/contractValidator";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const WASM_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasm/engine.wasm");
const UI_COVERAGE_PATH = path.join(REPO_ROOT, "tests/engine_contract/ui_coverage.json");

type UiCoverage = {
  static_requests: Array<{ id: string; op: string; params?: Record<string, unknown> }>;
};

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function wirePayload(op: string, params: Record<string, unknown>): string {
  return JSON.stringify({ op, params });
}

async function loadWasm() {
  const bytes = await fs.promises.readFile(WASM_PATH);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  return instantiateWasmEngine(buffer);
}

async function resolveWire(
  instance: Awaited<ReturnType<typeof loadWasm>>,
  op: string,
  params: Record<string, unknown>,
): Promise<void> {
  const raw = executeWasmQuery(instance, wirePayload(op, params));
  const envelope = parseContractEnvelope(raw);
  assert(envelope.status === "ok", `${op} must resolve (got ${envelope.error ?? envelope.status})`);
}

async function main(): Promise<void> {
  assert(fs.existsSync(WASM_PATH), `missing staged WASM: ${WASM_PATH}`);
  const ui = JSON.parse(fs.readFileSync(UI_COVERAGE_PATH, "utf8")) as UiCoverage;
  const instance = await loadWasm();

  console.log("Contract parity (UI wire → WASM golden)...\n");

  for (const entry of ui.static_requests) {
    await resolveWire(instance, entry.op, entry.params ?? {});
    console.log(`  ok ${entry.id}`);
  }

  const nowRaw = executeWasmQuery(instance, wirePayload("calendar.now", {}));
  const nowEnv = parseContractEnvelope(nowRaw);
  assert(nowEnv.status === "ok", "calendar.now must resolve for derived coverage");
  const now = nowEnv.result as {
    mayan_atomic_s?: number;
    zodiac_window_index?: number;
  };

  if (now.zodiac_window_index != null) {
    await resolveWire(instance, "calendar.month", {
      zodiac_window_index: now.zodiac_window_index,
    });
    console.log("  ok calendar_month_zw (derived)");

    for (const [id, op, direction] of [
      ["navigate_month_fwd", "calendar.navigate.month", 1],
      ["navigate_month_back", "calendar.navigate.month", -1],
      ["navigate_year_fwd", "calendar.navigate.year", 1],
      ["navigate_year_back", "calendar.navigate.year", -1],
    ] as const) {
      await resolveWire(instance, op, {
        zodiac_window_index: now.zodiac_window_index,
        direction,
      });
      console.log(`  ok ${id} (derived)`);
    }
  }

  if (now.mayan_atomic_s != null) {
    await resolveWire(instance, "calendar.snapshot", { t: now.mayan_atomic_s });
    console.log("  ok calendar_snapshot_t (derived)");
    await resolveWire(instance, "cosmology.live", { t: now.mayan_atomic_s });
    console.log("  ok cosmology_live_t (derived)");
  }

  console.log("\nCONTRACT_PARITY_OK");
}

main().catch((error) => {
  console.error("\nContract parity FAILED:", error);
  process.exit(1);
});
