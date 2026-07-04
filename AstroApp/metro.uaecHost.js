/**
 * Metro dev-server UAEC host — serves the same /assets/* contract as static export.
 *
 * Metro adapts to UAEC; the resolver remains environment-neutral.
 */

const fs = require("fs");
const path = require("path");

/** UAEC HTTP contract (must match resolveEngineArtifacts UAEC_PATHS + static export layout). */
const UAEC_ROUTE_MAP = {
  "/assets/wasm/engine.wasm": "wasm/engine.wasm",
  "/assets/wasmManifest.json": "wasmManifest.json",
  "/assets/aevara_state.json": "aevara_state.json",
  "/assets/artifact_pack.json": "artifact_pack.json",
  "/assets/uaec_manifest.json": "uaec_manifest.json",
};

const UAEC_CONTENT_TYPES = {
  ".wasm": "application/wasm",
  ".json": "application/json",
};

function resolveUaecAssetPath(assetsRoot, urlPath) {
  const relative = UAEC_ROUTE_MAP[urlPath];
  if (!relative) {
    return null;
  }
  const filePath = path.resolve(assetsRoot, relative);
  const normalizedRoot = path.resolve(assetsRoot);
  if (!filePath.startsWith(normalizedRoot + path.sep) && filePath !== normalizedRoot) {
    return null;
  }
  return filePath;
}

function attachUaecHostMiddleware(config, projectRoot) {
  const assetsRoot = path.resolve(projectRoot, "assets");
  const previousEnhance = config.server?.enhanceMiddleware;

  config.server = {
    ...config.server,
    enhanceMiddleware: (middleware, metroServer) => {
      const inner =
        typeof previousEnhance === "function"
          ? previousEnhance(middleware, metroServer)
          : middleware;

      return (req, res, next) => {
        const urlPath = (req.url || "").split("?")[0];
        const filePath = resolveUaecAssetPath(assetsRoot, urlPath);
        if (!filePath) {
          return inner(req, res, next);
        }

        if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
          res.statusCode = 404;
          res.setHeader("Content-Type", "text/plain; charset=utf-8");
          res.end(`UAEC artifact missing: ${urlPath}`);
          return;
        }

        const ext = path.extname(filePath);
        res.statusCode = 200;
        res.setHeader("Content-Type", UAEC_CONTENT_TYPES[ext] || "application/octet-stream");
        res.setHeader("Cache-Control", "no-store");
        fs.createReadStream(filePath).pipe(res);
      };
    },
  };

  return config;
}

module.exports = {
  UAEC_ROUTE_MAP,
  attachUaecHostMiddleware,
  resolveUaecAssetPath,
};
