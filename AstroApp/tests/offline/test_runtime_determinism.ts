/**
 * OBS-3E / 3EF — Offline runtime determinism certification.
 * Run: npx tsx tests/offline/test_runtime_determinism.ts (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  bootstrapCertifiedOffline,
  CERTIFIED_OFFLINE_ATOMIC_T,
  probeCalendarSnapshot,
  probeCosmologyState,
  resetOfflineCertificationRuntime,
  stableStringify,
} from "../../src/runtime/bootstrap/OfflineCertification";
import { resolveExpoBundleRoot } from "../../src/runtime/bootstrap/ResolvedRuntimeBundle";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");
const EXPO_BUNDLE_ROOT = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function runDeterministicProbe(): Promise<{ calendar: string; cosmology: string }> {
  await resetOfflineCertificationRuntime();
  await bootstrapCertifiedOffline({ shell: "expo", repoRoot: REPO_ROOT });

  const calendar = stableStringify(await probeCalendarSnapshot(CERTIFIED_OFFLINE_ATOMIC_T));
  const cosmology = stableStringify(await probeCosmologyState(CERTIFIED_OFFLINE_ATOMIC_T));
  return { calendar, cosmology };
}

async function test_repeat_execution_byte_equivalent(): Promise<void> {
  const first = await runDeterministicProbe();
  const second = await runDeterministicProbe();

  assert(first.calendar === second.calendar, "calendar snapshot determinism");
  assert(first.cosmology === second.cosmology, "cosmology state determinism");
  assert(first.calendar.length > 0, "calendar output non-empty");
  assert(first.cosmology.length > 0, "cosmology output non-empty");
}

async function test_same_bundle_same_timestamp(): Promise<void> {
  await resetOfflineCertificationRuntime();
  const bundleA = await bootstrapCertifiedOffline({ shell: "expo", repoRoot: REPO_ROOT });

  const calendarA = stableStringify(await probeCalendarSnapshot(CERTIFIED_OFFLINE_ATOMIC_T));
  const cosmicA = stableStringify(await probeCosmologyState(CERTIFIED_OFFLINE_ATOMIC_T));

  await resetOfflineCertificationRuntime();
  const bundleB = await bootstrapCertifiedOffline({ shell: "expo", repoRoot: REPO_ROOT });

  assert(bundleA.manifest.bundle_id === bundleB.manifest.bundle_id, "same bundle identity");

  const calendarB = stableStringify(await probeCalendarSnapshot(CERTIFIED_OFFLINE_ATOMIC_T));
  const cosmicB = stableStringify(await probeCosmologyState(CERTIFIED_OFFLINE_ATOMIC_T));

  assert(calendarA === calendarB, "calendar state A === A");
  assert(cosmicA === cosmicB, "cosmic state A === A");
}

async function main(): Promise<void> {
  console.log("Offline runtime determinism certification (OBS-3E / 3EF)...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(`SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT}`);
    process.exit(1);
  }

  const tests: Array<[string, () => Promise<void>]> = [
    ["repeat execution byte-equivalent", test_repeat_execution_byte_equivalent],
    ["same bundle + timestamp deterministic", test_same_bundle_same_timestamp],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  console.log(`\nAll ${tests.length} determinism certification tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
