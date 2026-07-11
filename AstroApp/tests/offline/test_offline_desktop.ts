/**
 * OBS-3E / 3ED — Desktop/Tauri offline certification (Node filesystem simulation).
 * Run: npx tsx tests/offline/test_offline_desktop.ts (from AstroApp/)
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
import { resolveDesktopBundleRoot } from "../../src/runtime/bootstrap/ResolvedRuntimeBundle";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");
const DESKTOP_BUNDLE_ROOT = path.join(
  REPO_ROOT,
  "dist",
  "artifacts",
  "desktop",
  "assets",
  "runtime_bundle",
);
const EXPO_FALLBACK = path.join(REPO_ROOT, "AstroApp", "assets", "runtime_bundle");
const TAURI_PAGE = "https://tauri.localhost/index.html";

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function withTauriWindow<T>(fn: () => T): T {
  const previous = globalThis.window;
  (globalThis as { window?: Window }).window = {
    location: { href: TAURI_PAGE, origin: new URL(TAURI_PAGE).origin },
  } as Window;
  try {
    return fn();
  } finally {
    if (previous === undefined) {
      delete (globalThis as { window?: Window }).window;
    } else {
      globalThis.window = previous;
    }
  }
}

async function test_desktop_embedded_url_contract(): Promise<void> {
  withTauriWindow(() => {
    const root = resolveDesktopBundleRoot();
    assert(root.includes("/assets/runtime_bundle"), `desktop URL root: ${root}`);
  });
}

async function test_desktop_offline_bootstrap(): Promise<void> {
  const bundleRoot = bundleRootHasManifest(DESKTOP_BUNDLE_ROOT) ? DESKTOP_BUNDLE_ROOT : EXPO_FALLBACK;
  if (!bundleRootHasManifest(bundleRoot)) {
    throw new Error("no desktop or expo runtime bundle available for certification");
  }

  const bundle = await bootstrapCertifiedOffline({ shell: "desktop", repoRoot: REPO_ROOT });
  assert(bundle.shell === "desktop", "desktop shell descriptor");
  assert(fs.existsSync(bundle.engines.cosmology.cosmology_bundle), "desktop cosmology zip");

  await probeCalendarSnapshot(CERTIFIED_OFFLINE_ATOMIC_T);
  await probeCosmologyState(CERTIFIED_OFFLINE_ATOMIC_T);
  assertCertifiedOfflineClean();
}

async function test_desktop_bundle_root_resolution(): Promise<void> {
  const root = resolveCertifiedBundleRoot({ shell: "desktop", repoRoot: REPO_ROOT });
  if (bundleRootHasManifest(root)) {
    assert(root.includes("runtime_bundle"), "desktop bundle root path");
  } else {
    assert(bundleRootHasManifest(EXPO_FALLBACK), "fallback expo bundle for CI");
  }
}

async function main(): Promise<void> {
  console.log("Desktop/Tauri offline certification (OBS-3E / 3ED)...\n");

  const tests: Array<[string, () => Promise<void>]> = [
    ["desktop embedded URL contract", test_desktop_embedded_url_contract],
    ["desktop bundle root resolution", test_desktop_bundle_root_resolution],
    ["desktop offline bootstrap + execute", test_desktop_offline_bootstrap],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  console.log(`\nAll ${tests.length} Desktop offline certification tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
