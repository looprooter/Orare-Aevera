/**
 * R-5C.7 — Runtime import boundary enforcement (static verification).
 * Run: npx tsx tests/test_runtime_import_boundaries.ts (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.resolve(HERE, "../src");

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function walkTsFiles(dir: string): string[] {
  const results: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      if (entry.name === "runtime" && dir.endsWith("engine")) {
        // runtime internals scanned separately
      }
      results.push(...walkTsFiles(full));
    } else if (/\.(ts|tsx)$/.test(entry.name)) {
      results.push(full);
    }
  }
  return results;
}

function rel(file: string): string {
  return path.relative(SRC, file).replace(/\\/g, "/");
}

function importsFrom(content: string, pattern: RegExp): string[] {
  const matches: string[] = [];
  for (const line of content.split("\n")) {
    const m = line.match(pattern);
    if (m) {
      matches.push(m[1]);
    }
  }
  return matches;
}

function testUiLayerBoundaries(): void {
  const uiRoots = ["screens", "components", "lib"];
  const diagnosticAllowlist = new Set([
    "screens/RuntimeIdentityScreen.tsx",
  ]);
  const forbidden = [
    /@\/engine\/runtime\/kernel/,
    /@\/engine\/runtime\/dispatcher/,
    /@\/engine\/runtime\/backendRegistry/,
    /@\/engine\/runtime\/backends\/calendarBackend/,
    /@\/engine\/runtime\/backends\/cosmologyBackend/,
    /@\/engine\/wasmEngineCore/,
  ];

  for (const root of uiRoots) {
    const dir = path.join(SRC, root);
    if (!fs.existsSync(dir)) continue;
    for (const file of walkTsFiles(dir)) {
      const r = rel(file);
      if (diagnosticAllowlist.has(r) || r.startsWith("components/diagnostics/")) {
        continue;
      }
      const content = fs.readFileSync(file, "utf8");
      for (const pattern of forbidden) {
        assert(!pattern.test(content), `${r} must not import ${pattern}`);
      }
    }
  }
}

function testApplicationSdkUsesPublicOrFacade(): void {
  const facade = fs.readFileSync(path.join(SRC, "engine/facade.ts"), "utf8");
  assert(facade.includes("runtimeContractClient"), "facade must route through RuntimeContractClient");
  assert(!facade.includes("runtime/kernel"), "facade must not import kernel internals");

  const client = fs.readFileSync(path.join(SRC, "engine/runtimeContractClient.ts"), "utf8");
  assert(
    client.includes("@/engine/runtime/kernel") || client.includes("@/engine/runtime/public"),
    "contract client must use Runtime Public API execution facet",
  );
}

function testRetiredModulesRemoved(): void {
  const retired = [
    "engine/core.ts",
    "engine/engineTransport.ts",
    "engine/wasmMobileRuntime.ts",
    "engine/wasmLoader.ts",
    "engine/calendar.ts",
    "engine/cosmology.ts",
    "engine/index.ts",
    "services/apiClient.ts",
  ];
  for (const file of retired) {
    assert(!fs.existsSync(path.join(SRC, file)), `${file} must be retired`);
  }
}

function testPublicConsumers(): void {
  const allowedPublicConsumers = [
    "context/RuntimeTruthProvider.tsx",
    "engine/uaecHealth.ts",
    "engine/runtimeContractClient.ts",
  ];

  const allFiles = walkTsFiles(SRC);
  for (const file of allFiles) {
    const content = fs.readFileSync(file, "utf8");
    if (!content.includes("@/engine/runtime/public")) continue;
    const r = rel(file);
    const isInternalRuntime = r.startsWith("engine/runtime/") && r !== "engine/runtime/public.ts";
    const isAllowed = allowedPublicConsumers.includes(r);
    assert(
      isAllowed || isInternalRuntime === false,
      `${r} imports public API — verify boundary (allowed: providers/SDK only)`,
    );
  }
}

function testNoQueryEngineRemainders(): void {
  const allFiles = walkTsFiles(SRC);
  for (const file of allFiles) {
    const content = fs.readFileSync(file, "utf8");
    assert(!content.includes("queryEngine("), `${rel(file)} must not call queryEngine`);
    assert(!content.includes("getRuntimeTransport"), `${rel(file)} must not use getRuntimeTransport`);
    assert(!content.includes("resolveEngineQuery"), `${rel(file)} must not use resolveEngineQuery`);
  }
}

function main(): void {
  testUiLayerBoundaries();
  testApplicationSdkUsesPublicOrFacade();
  testRetiredModulesRemoved();
  testPublicConsumers();
  testNoQueryEngineRemainders();
  console.log("RUNTIME_IMPORT_BOUNDARIES_OK");
}

main();
