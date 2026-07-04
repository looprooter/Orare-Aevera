/**
 * Aevara certification consumer — pure mapping tests (Phase 4 Step 2).
 * Run: npx tsx tests/test_aevara_certification_consumer.ts
 */

import {
  getCertificationStatus,
  getCertificationSummary,
  logCertificationDiagnostics,
} from "../src/engine/certification/aevaraCertificationConsumer";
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

const TAURI_CA_WITH_OPTIONAL_CB: CertificationInput = {
  levels: { artifact: "pass", runtime: "pass", oracle: "pass" },
  capabilities: {
    "calendar.now": "ok",
    "calendar.ast": "ok",
    health: "unavailable",
    "cosmology.live": "unavailable",
  },
};

function testNodeCertified(): void {
  const status = getCertificationStatus("node", NODE_OK);
  assert(status.certified, "node certified");
  assert(status.capabilityStatus["C-B"] === "ok", "node C-B ok");
  const summary = getCertificationSummary("node", NODE_OK);
  assert(summary.statusLabel === "CERTIFIED", "node summary CERTIFIED");
  assert(summary.color === "green", "node green");
}

function testExpoCertified(): void {
  const status = getCertificationStatus("expo-web", EXPO_OK);
  assert(status.certified, "expo-web certified");
  assert(status.capabilityStatus["C-B"] === "unavailable", "expo C-B unavailable");
  const summary = getCertificationSummary("expo-web", EXPO_OK);
  assert(summary.statusLabel === "CERTIFIED", "expo CERTIFIED");
}

function testStaticPartial(): void {
  const status = getCertificationStatus("static", STATIC_PARTIAL);
  assert(!status.certified, "static not certified when oracle fails");
  const summary = getCertificationSummary("static", STATIC_PARTIAL);
  assert(summary.statusLabel === "PARTIAL", "static PARTIAL when L0+L1 pass");
  assert(summary.color === "yellow", "static yellow");
}

function testTauriOptionalCB(): void {
  const status = getCertificationStatus("tauri", TAURI_CA_WITH_OPTIONAL_CB);
  assert(status.certified, "tauri certified with C-A only");
  assert(status.capabilityStatus["C-B"] === "unavailable", "tauri C-B optional unavailable");
}

function testNoInputMutation(): void {
  const input: CertificationInput = {
    levels: { artifact: "pass", runtime: "pass", oracle: "pass" },
    capabilities: { "calendar.now": "ok", "calendar.ast": "ok" },
  };
  const frozen = JSON.stringify(input);
  getCertificationStatus("expo-web", input);
  getCertificationSummary("expo-web", input);
  logCertificationDiagnostics("expo-web", input);
  assert(JSON.stringify(input) === frozen, "input not mutated");
}

function testDiagnosticsPayload(): void {
  const payload = logCertificationDiagnostics("expo-web", EXPO_OK);
  assert(payload.target === "expo-web", "payload target");
  assert(typeof payload.timestamp === "string", "payload timestamp");
  assert(payload.evaluation.certified === true, "payload evaluation");
  assert(payload.summary.statusLabel === "CERTIFIED", "payload summary");
  assert(payload.status.certified === true, "payload status");
}

function main(): void {
  console.log("Aevara certification consumer tests...\n");
  testNodeCertified();
  testExpoCertified();
  testStaticPartial();
  testTauriOptionalCB();
  testNoInputMutation();
  testDiagnosticsPayload();
  console.log("  ok node CERTIFIED");
  console.log("  ok expo-web CERTIFIED (C-B unavailable)");
  console.log("  ok static PARTIAL");
  console.log("  ok tauri optional C-B");
  console.log("  ok no input mutation");
  console.log("  ok diagnostics payload");
  console.log("\nAll certification consumer tests passed.");
}

main();
