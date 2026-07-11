/**
 * OBS-3E / 3EE — Runtime dependency closure audit.
 * Run: npx tsx tests/offline/test_runtime_dependency_closure.ts (from AstroApp/)
 */

import path from "node:path";
import { fileURLToPath } from "node:url";

import { auditRuntimeDependencyClosure } from "../../src/runtime/bootstrap/OfflineCertification";
import {
  DISCOVERY_FORBIDDEN_MESSAGE,
  requiresResolvedRuntimeBundle,
  setRuntimeExecutionPolicyForTests,
} from "../../src/runtime/bootstrap/RuntimeExecutionPolicy";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function test_certified_policy_requires_bundle(): void {
  setRuntimeExecutionPolicyForTests("certified");
  assert(requiresResolvedRuntimeBundle(), "certified requires bundle");
}

function test_dependency_closure_gates(): void {
  const report = auditRuntimeDependencyClosure(REPO_ROOT);

  assert(report.requiresBundle, "report requires bundle");
  assert(report.certifiedGates.length >= 5, `certified gates: ${report.certifiedGates.length}`);
  assert(report.allowedSources.length >= 4, "allowed sources documented");

  const gateText = report.certifiedGates.join("\n");
  assert(gateText.includes("assertCertifiedRuntimeBundle"), "calendar/cosmology gate");
  assert(gateText.includes("assertArtifactDiscoveryAllowed"), "discovery gate");
  assert(gateText.includes("verifyRuntimeBundleIntegrity"), "witness gate");
  assert(gateText.includes("allowArtifactDiscovery"), "pyodide gate");
}

function test_development_only_paths_documented(): void {
  const report = auditRuntimeDependencyClosure(REPO_ROOT);
  const symbols = report.developmentOnlyPaths.map((entry) => entry.symbol);

  assert(symbols.includes("UAEC_PATHS"), "UAEC_PATHS documented");
  assert(symbols.includes("PYODIDE_INDEX_URL"), "PYODIDE_INDEX_URL documented");
  assert(symbols.includes("/artifacts/pyodide/"), "/artifacts/pyodide documented");

  for (const entry of report.developmentOnlyPaths) {
    assert(entry.gated, `${entry.symbol} must be gated`);
  }
}

function test_discovery_forbidden_message(): void {
  assert(
    DISCOVERY_FORBIDDEN_MESSAGE.includes("not permitted"),
    "semantic discovery message",
  );
}

async function main(): Promise<void> {
  console.log("Runtime dependency closure audit (OBS-3E / 3EE)...\n");

  const tests: Array<[string, () => void | Promise<void>]> = [
    ["certified policy requires bundle", test_certified_policy_requires_bundle],
    ["dependency closure gates", test_dependency_closure_gates],
    ["development-only paths documented", test_development_only_paths_documented],
    ["discovery forbidden message", test_discovery_forbidden_message],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  const report = auditRuntimeDependencyClosure(REPO_ROOT);
  console.log("\nDependency closure summary:");
  console.log(`  policy: ${report.policy}`);
  console.log(`  certified gates: ${report.certifiedGates.length}`);
  console.log(`  development-only symbols: ${report.developmentOnlyPaths.length}`);

  console.log(`\nAll ${tests.length} dependency closure tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
