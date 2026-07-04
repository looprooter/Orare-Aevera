/**
 * Aevara certification policy — pure evaluation tests (Phase 4 Step 1).
 * Run: npx tsx tests/test_aevara_certification_policy.ts
 */

import {
  evaluateCertification,
  getCertificationRule,
  requiresCapability,
  requiresLevel,
} from "../src/engine/certification/aevaraCertificationPolicy";

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function testNodeFullCertification(): void {
  const result = evaluateCertification("node", {
    levels: { artifact: "pass", runtime: "pass", oracle: "pass" },
    capabilities: {
      "calendar.now": "ok",
      "calendar.ast": "ok",
      health: "ok",
      "cosmology.live": "ok",
    },
  });
  assert(result.certified, "node full certification");
  assert(result.missing.length === 0, "node no missing");
}

function testExpoWebCAOnly(): void {
  const result = evaluateCertification("expo-web", {
    levels: { artifact: "pass", runtime: "pass", oracle: "pass" },
    capabilities: {
      "calendar.now": "ok",
      "calendar.ast": "ok",
      health: "unavailable",
      "cosmology.live": "unavailable",
    },
  });
  assert(result.certified, "expo-web C-A certified with C-B unavailable");
}

function testExpoWebFailsWithoutOracle(): void {
  const result = evaluateCertification("expo-web", {
    levels: { artifact: "pass", runtime: "pass", oracle: "fail" },
    capabilities: { "calendar.now": "ok", "calendar.ast": "ok" },
  });
  assert(!result.certified, "expo-web fails when oracle fails");
  assert(result.missing.some((m) => m.includes("L2_ORACLE")), "oracle missing listed");
}

function testNodeFailsWhenCBUnavailable(): void {
  const result = evaluateCertification("node", {
    levels: { artifact: "pass", runtime: "pass", oracle: "pass" },
    capabilities: {
      "calendar.now": "ok",
      "calendar.ast": "ok",
      health: "unavailable",
      "cosmology.live": "unavailable",
    },
  });
  assert(!result.certified, "node requires C-B ok");
  assert(result.missing.some((m) => m.includes("C-B")), "C-B missing listed");
}

function testPolicyHelpers(): void {
  assert(requiresCapability("node", "C-B"), "node requires C-B");
  assert(!requiresCapability("static", "C-B"), "static does not require C-B");
  assert(requiresLevel("node", "L3_CAPABILITY"), "node requires L3");
  assert(!requiresLevel("static", "L3_CAPABILITY"), "static no L3 level flag");
  assert(getCertificationRule("tauri").requiredCapabilities.includes("C-A"), "tauri C-A");
}

function main(): void {
  console.log("Aevara certification policy tests...\n");
  testPolicyHelpers();
  testNodeFullCertification();
  testExpoWebCAOnly();
  testExpoWebFailsWithoutOracle();
  testNodeFailsWhenCBUnavailable();
  console.log("  ok policy helpers");
  console.log("  ok node full certification");
  console.log("  ok expo-web C-A only (unavailable not failure for C-B)");
  console.log("  ok expo-web oracle failure detection");
  console.log("  ok node C-B requirement");
  console.log("\nAll certification policy tests passed.");
}

main();
