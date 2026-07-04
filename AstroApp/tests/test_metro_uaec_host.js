/**
 * Metro UAEC host contract — route map must resolve to mirrored AstroApp/assets files.
 * Run: node tests/test_metro_uaec_host.js
 */

const fs = require("fs");
const path = require("path");

const {
  UAEC_ROUTE_MAP,
  resolveUaecAssetPath,
} = require("../metro.uaecHost");

const ASSETS_ROOT = path.resolve(__dirname, "../assets");

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

function main() {
  for (const [urlPath, relative] of Object.entries(UAEC_ROUTE_MAP)) {
    const resolved = resolveUaecAssetPath(ASSETS_ROOT, urlPath);
    assert(resolved, `missing route resolution for ${urlPath}`);
    assert(
      resolved.endsWith(relative.replace(/\//g, path.sep)),
      `path mismatch for ${urlPath}`,
    );

    if (relative === "uaec_manifest.json") {
      continue;
    }

    assert(fs.existsSync(resolved), `UAEC asset missing on disk: ${relative}`);
  }

  assert(
    resolveUaecAssetPath(ASSETS_ROOT, "/assets/wasm/../wasmManifest.json") === null,
    "path traversal must be rejected",
  );

  console.log("  ok metro UAEC route map");
  console.log("  ok mirrored AstroApp/assets files present");
}

main();
