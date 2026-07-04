/**
 * Runtime attestation — Node oracle probe (Execution Phase 02).
 * Run: EXPO_PUBLIC_RUNTIME_MODE=wasm npx tsx tests/test_runtime_attestation.ts
 *
 * Full collectRuntimeAttestation() runs in Expo/browser (requires react-native).
 * This test validates the L2 oracle probe and C-A capabilities via wasmEngineCore.
 */

process.env.EXPO_PUBLIC_RUNTIME_MODE = "wasm";

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  CAPABILITY_TIER_A,
  CAPABILITY_TIER_B,
  ORACLE_EXECUTION_PROBE,
} from "../src/engine/attestation/capabilities";
import {
  executeWasmQuery,
  instantiateWasmEngine,
} from "../src/engine/wasmEngineCore";
import { parseContractEnvelope } from "../src/shared/contractValidator";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const WASM_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasm/engine.wasm");

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function probeOp(
  instance: Awaited<ReturnType<typeof instantiateWasmEngine>>,
  op: string,
  params: Record<string, unknown>,
): Promise<"ok" | "unavailable" | "error"> {
  const raw = executeWasmQuery(instance, JSON.stringify({ op, params }));
  const envelope = parseContractEnvelope(raw);
  if (envelope.status === "ok") {
    return "ok";
  }
  if (envelope.error === "host engine unavailable") {
    return "unavailable";
  }
  return "error";
}

async function main(): Promise<void> {
  console.log("Runtime attestation probe tests...\n");

  assert(ORACLE_EXECUTION_PROBE.op === "calendar.now", "oracle probe op");
  assert(Object.keys(CAPABILITY_TIER_A).length >= 2, "C-A tier defined");
  assert(Object.keys(CAPABILITY_TIER_B).length >= 2, "C-B tier defined");

  const bytes = await fs.promises.readFile(WASM_PATH);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  const instance = await instantiateWasmEngine(buffer);

  const oracle = await probeOp(instance, ORACLE_EXECUTION_PROBE.op, ORACLE_EXECUTION_PROBE.params);
  assert(oracle === "ok", "L2 oracle (calendar.now) must pass");

  for (const spec of Object.values(CAPABILITY_TIER_A)) {
    const status = await probeOp(instance, spec.op, spec.params);
    assert(status === "ok", `C-A ${spec.op} must pass in Node`);
  }

  for (const spec of Object.values(CAPABILITY_TIER_B)) {
    const status = await probeOp(instance, spec.op, spec.params);
    assert(status === "ok" || status === "unavailable", `C-B ${spec.op} ok or unavailable`);
  }

  const example = {
    schema: "orae-runtime-attestation/v1",
    levels: { artifact: "pass", runtime: "pass", oracle: "pass" },
    capabilities: {
      "calendar.now": "ok",
      "calendar.ast": "ok",
      health: "ok",
      "cosmology.live": "ok",
    },
    host_dependency: "optional",
  };

  console.log("  example attestation shape:", JSON.stringify(example, null, 2));
  console.log("\n  ok runtime attestation probes");
}

main().catch((error) => {
  console.error("Runtime attestation FAILED:", error);
  process.exit(1);
});
