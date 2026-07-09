/**
 * Runtime truth projection tests — Phase R-4C.
 * Run: npx tsx tests/test_runtime_truth_projection.ts (from AstroApp/)
 */

import type { RuntimeHealth, RuntimeStatus } from "../src/engine/runtime/kernel/RuntimeStatus";
import { projectCapabilities } from "../src/engine/runtime/truth/projectCapabilities";
import { projectRuntimeAttestation } from "../src/engine/runtime/truth/projectAttestation";
import {
  projectEngineReady,
  projectOracleExecuting,
} from "../src/engine/runtime/truth/projectReadiness";
import { projectUaecHealth } from "../src/engine/runtime/truth/projectUaecHealth";

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function readyStatus(): RuntimeStatus {
  return {
    state: "ready",
    initializedAt: 1,
    backends: {
      calendar: { id: "calendar", state: "ready" },
      cosmology: { id: "cosmology", state: "ready" },
    },
  };
}

function readyHealth(): RuntimeHealth {
  return {
    status: "ok",
    state: "ready",
    backends: {
      calendar: { status: "ok" },
      cosmology: { status: "ok" },
    },
  };
}

function main(): void {
  console.log("Runtime truth projection (R-4C)...\n");

  const status = readyStatus();
  const health = readyHealth();

  assert(projectOracleExecuting(status, health) === true, "oracle executing when ready");
  assert(projectEngineReady(status, health) === true, "engine ready when ready");

  const failedHealth: RuntimeHealth = {
    ...health,
    status: "failed",
    backends: {
      calendar: { status: "failed", detail: "wasm failed" },
      cosmology: { status: "ok" },
    },
  };
  assert(projectEngineReady(status, failedHealth) === false, "engine not ready when failed");
  assert(projectOracleExecuting(status, failedHealth) === false, "oracle not executing when calendar failed");

  const caps = projectCapabilities(readyHealth());
  assert(caps["calendar.now"] === "ok", "calendar capability ok");
  assert(caps["cosmology.live"] === "ok", "cosmology capability ok");
  assert(caps.health === "ok", "health capability ok");

  const degraded: RuntimeHealth = {
    status: "degraded",
    state: "ready",
    backends: {
      calendar: { status: "degraded", detail: "not loaded" },
      cosmology: { status: "ok" },
    },
  };
  const degradedCaps = projectCapabilities(degraded);
  assert(degradedCaps["calendar.now"] === "unavailable", "degraded calendar unavailable");
  assert(degradedCaps["cosmology.live"] === "ok", "cosmology still ok");

  const attestation = projectRuntimeAttestation(status, health, { timestamp: "fixed-ts" });
  assert(attestation.schema === "orae-runtime-attestation/v1", "attestation schema");
  assert(attestation.timestamp === "fixed-ts", "attestation timestamp");
  assert(attestation.levels.runtime === "pass" || attestation.levels.artifact === "fail", "L1/L0 from rules");
  assert(attestation.levels.oracle === "pass", "L2 pass when ready + calendar ok");
  assert(attestation.capabilities["calendar.now"] === "ok", "L3 calendar");

  const uaec = projectUaecHealth(readyHealth());
  assert(uaec.runtime === "uaec-browser", "uaec runtime label");
  assert(uaec.engine === "active", "uaec engine active");
  assert(uaec.diagnostics?.wasm === "loaded", "uaec wasm loaded");
  assert(uaec.host_dependency === "none", "uaec host none");

  const uaecDegraded = projectUaecHealth(degraded);
  assert(uaecDegraded.diagnostics?.wasm === "not_loaded", "uaec wasm not_loaded when degraded");

  console.log("  ok readiness projections");
  console.log("  ok capability projections");
  console.log("  ok attestation projection");
  console.log("  ok UAEC health projection");
  console.log("\nRUNTIME_TRUTH_PROJECTION_OK");
}

main();
