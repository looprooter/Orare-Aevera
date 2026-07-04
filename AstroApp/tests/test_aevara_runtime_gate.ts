/**
 * Aevara runtime gate simulation tests (Phase 4 Step 3).
 * Run: npx tsx tests/test_aevara_runtime_gate.ts
 */

import { getCertificationStatus } from "../src/engine/certification/aevaraCertificationConsumer";
import type { CertificationStatus } from "../src/engine/certification/aevaraCertificationConsumer";
import { evaluateRuntimeGate } from "../src/engine/certification/aevaraRuntimeGate";
import type { CertificationInput } from "../src/engine/certification/aevaraCertificationPolicy";

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

const NODE_OK: CertificationInput = {
  levels: { artifact: "pass", runtime: "pass", oracle: "pass" },
  capabilities: {
    "calendar.now": "ok",
    "calendar.ast": "ok",
    health: "ok",
    "cosmology.live": "ok",
  },
};

const EXPO_OK: CertificationInput = {
  levels: { artifact: "pass", runtime: "pass", oracle: "pass" },
  capabilities: {
    "calendar.now": "ok",
    "calendar.ast": "ok",
    health: "unavailable",
    "cosmology.live": "unavailable",
  },
};

const STATIC_PARTIAL: CertificationInput = {
  levels: { artifact: "pass", runtime: "pass", oracle: "fail" },
  capabilities: {
    "calendar.now": "ok",
    "calendar.ast": "ok",
    health: "unavailable",
    "cosmology.live": "unavailable",
  },
};

const NO_ARTIFACT: CertificationInput = {
  levels: { artifact: "fail", runtime: "pass", oracle: "pass" },
  capabilities: {
    "calendar.now": "ok",
    "calendar.ast": "ok",
  },
};

function testNodeAllow(): void {
  const status = getCertificationStatus("node", NODE_OK);
  const gate = evaluateRuntimeGate("node", status);
  assert(gate.decision === "ALLOW", "node certified → ALLOW");
  assert(gate.certified, "node gate certified flag");
}

function testExpoAllowWithoutCB(): void {
  const status = getCertificationStatus("expo-web", EXPO_OK);
  const gate = evaluateRuntimeGate("expo-web", status);
  assert(gate.decision === "ALLOW", "expo C-B unavailable but certified → ALLOW");
  assert(status.capabilityStatus["C-B"] === "unavailable", "expo C-B unavailable");
}

function testStaticBlockEligible(): void {
  const status = getCertificationStatus("static", STATIC_PARTIAL);
  const gate = evaluateRuntimeGate("static", status);
  assert(gate.decision === "BLOCK_ELIGIBLE", "static missing oracle → BLOCK_ELIGIBLE");
  assert(
    gate.explanation.includes("Oracle") || gate.missing.some((m) => m.startsWith("L2_ORACLE")),
    "static oracle explanation or missing",
  );
  assert(gate.futureBehavior.includes("fail release"), "static future block");
}

function testMissingArtifactBlockEligible(): void {
  const status = getCertificationStatus("expo-web", NO_ARTIFACT);
  const gate = evaluateRuntimeGate("expo-web", status);
  assert(gate.decision === "BLOCK_ELIGIBLE", "missing artifact → BLOCK_ELIGIBLE");
  assert(gate.explanation.includes("Artifact"), "artifact explanation");
}

function testAllowWithWarningsBranch(): void {
  const status: CertificationStatus = {
    target: "expo-web",
    certified: false,
    levelStatus: { artifact: "pass", runtime: "pass", oracle: "pass" },
    capabilityStatus: { "C-A": "ok", "C-B": "unavailable" },
    missing: ["future-soft-req (informational only)"],
  };
  const gate = evaluateRuntimeGate("expo-web", status);
  assert(gate.decision === "ALLOW_WITH_WARNINGS", "non-blocking missing → ALLOW_WITH_WARNINGS");
}

function testNoStatusMutation(): void {
  const status = getCertificationStatus("node", NODE_OK);
  const frozen = JSON.stringify(status);
  evaluateRuntimeGate("node", status);
  assert(JSON.stringify(status) === frozen, "certification status not mutated");
}

function main(): void {
  console.log("Aevara runtime gate simulation tests...\n");
  testNodeAllow();
  testExpoAllowWithoutCB();
  testStaticBlockEligible();
  testMissingArtifactBlockEligible();
  testAllowWithWarningsBranch();
  testNoStatusMutation();
  console.log("  ok node → ALLOW");
  console.log("  ok expo-web → ALLOW (C-B not required)");
  console.log("  ok static → BLOCK_ELIGIBLE");
  console.log("  ok missing artifact → BLOCK_ELIGIBLE");
  console.log("  ok ALLOW_WITH_WARNINGS branch");
  console.log("  ok no status mutation");
  console.log("\nAll runtime gate simulation tests passed.");
}

main();
