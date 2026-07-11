/**
 * OBS-3E / 3EB — Web static offline certification (Node filesystem simulation).
 * Run: npx tsx tests/offline/test_offline_web.ts (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  assertCertifiedOfflineClean,
  bootstrapCertifiedOffline,
  CERTIFIED_OFFLINE_ATOMIC_T,
  bundleRootHasManifest,
  probeCalendarSnapshot,
  probeCosmologyState,
  resolveCertifiedBundleRoot,
} from "../../src/runtime/bootstrap/OfflineCertification";
import { resolveWebBundleRoot } from "../../src/runtime/bootstrap/ResolvedRuntimeBundle";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");
const WEB_BUNDLE_ROOT = path.join(
  REPO_ROOT,
  "dist",
  "artifacts",
  "frontend",
  "assets",
  "runtime_bundle",
);
const EXPO_FALLBACK = path.join(REPO_ROOT, "AstroApp", "assets", "runtime_bundle");

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function test_web_static_url_contract(): Promise<void> {
  const urlRoot = resolveWebBundleRoot();
  assert(urlRoot.includes("/assets/runtime_bundle"), `web URL root: ${urlRoot}`);
}

async function test_web_offline_bootstrap(): Promise<void> {
  const bundleRoot = bundleRootHasManifest(WEB_BUNDLE_ROOT) ? WEB_BUNDLE_ROOT : EXPO_FALLBACK;
  if (!bundleRootHasManifest(bundleRoot)) {
    throw new Error("no web or expo runtime bundle available for certification");
  }

  const bundle = await bootstrapCertifiedOffline({ shell: "web", repoRoot: REPO_ROOT });
  assert(bundle.shell === "web", "web shell descriptor");
  assert(fs.existsSync(bundle.engines.calendar.wasm), "web calendar wasm path");

  await probeCalendarSnapshot(CERTIFIED_OFFLINE_ATOMIC_T);
  await probeCosmologyState(CERTIFIED_OFFLINE_ATOMIC_T);
  assertCertifiedOfflineClean();
}

async function test_web_bundle_root_resolution(): Promise<void> {
  const root = resolveCertifiedBundleRoot({ shell: "web", repoRoot: REPO_ROOT });
  if (bundleRootHasManifest(root)) {
    assert(root.includes("runtime_bundle"), "web bundle root path");
  } else {
    assert(bundleRootHasManifest(EXPO_FALLBACK), "fallback expo bundle for CI");
  }
}

async function main(): Promise<void> {
  console.log("Web static offline certification (OBS-3E / 3EB)...\n");

  const tests: Array<[string, () => Promise<void>]> = [
    ["web static URL contract", test_web_static_url_contract],
    ["web bundle root resolution", test_web_bundle_root_resolution],
    ["web offline bootstrap + execute", test_web_offline_bootstrap],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  console.log(`\nAll ${tests.length} Web offline certification tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
