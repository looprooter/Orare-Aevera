/** @type {import('expo/metro-config').MetroConfig} */
const { getDefaultConfig } = require("expo/metro-config");
const { resolve: metroResolve } = require("metro-resolver");
const fs = require("fs");
const path = require("path");
const { attachUaecHostMiddleware } = require("./metro.uaecHost");

const OFFLINE_BUILD =
  process.env.EXPO_PUBLIC_RUNTIME_MODE === "release" ||
  process.env.EXPO_PUBLIC_RUNTIME_MODE === "wasm";

/** Release builds swap dev HTTP modules for string-free stubs (Phase 27C.5). */
const OFFLINE_STUBS = {
  "@/engine/devTransport": "src/engine/devTransport.release.stub.ts",
  "@/config/endpoints": "src/config/endpoints.release.stub.ts",
  "@/engine/facadeDev": "src/engine/facadeDev.release.stub.ts",
  "@/context/BackendProviderDev": "src/context/BackendProviderDev.release.stub.ts",
};

const projectRoot = __dirname;
const monorepoRoot = path.resolve(projectRoot, "..");
const pyodideBridgeRoot = path.resolve(monorepoRoot, "wasm", "pyodide_bridge");
const pyodideBridgeLink = path.join(projectRoot, "pyodide_bridge");

if (!fs.existsSync(pyodideBridgeLink)) {
  fs.symlinkSync(pyodideBridgeRoot, pyodideBridgeLink, "junction");
}

const config = getDefaultConfig(projectRoot);

// engineTransport.ts imports ../../../wasm/pyodide_bridge/*; junction at AstroApp/pyodide_bridge keeps a single source tree.
config.watchFolders = [...config.watchFolders, pyodideBridgeRoot];
config.resolver.nodeModulesPaths = [path.resolve(projectRoot, "node_modules")];

function resolveSourceFile(basePath, context, platform) {
  const sourceExts = context.sourceExts ?? ["ts", "tsx", "js", "jsx", "json"];
  // Match Metro/React Native order: .<platform>, .native, then bare.
  const platformSuffixes = platform
    ? [`.${platform}`, ".native", ""]
    : [""];

  for (const platformSuffix of platformSuffixes) {
    for (const ext of sourceExts) {
      const candidate = `${basePath}${platformSuffix}.${ext}`;
      if (fs.existsSync(candidate)) {
        return { type: "sourceFile", filePath: candidate };
      }
    }
  }

  for (const platformSuffix of platformSuffixes) {
    for (const ext of sourceExts) {
      const candidate = path.join(basePath, `index${platformSuffix}.${ext}`);
      if (fs.existsSync(candidate)) {
        return { type: "sourceFile", filePath: candidate };
      }
    }
  }

  return null;
}

/** Metro blocks relative imports outside projectRoot; redirect wasm imports to the in-app junction. */
function resolveMonorepoWasmImport(context, moduleName, platform) {
  if (!moduleName.startsWith(".")) {
    return null;
  }
  const absBase = path.resolve(path.dirname(context.originModulePath), moduleName);
  const relative = path.relative(pyodideBridgeRoot, absBase);
  if (relative.startsWith("..") || path.isAbsolute(relative)) {
    return null;
  }
  const inProjectBase = path.join(pyodideBridgeLink, relative);
  return resolveSourceFile(inProjectBase, context, platform);
}

config.resolver.assetExts.push("wasm");
config.resolver.assetExts.push("zip");
config.resolver.assetExts.push("sha256");
config.resolver.assetExts.push("asset");
config.resolver.assetExts.push("html");

/** Present UAEC /assets/* contract on Metro dev server (parity with static export). */
attachUaecHostMiddleware(config, __dirname);

function resolveRuntimeBundleAsset(moduleName) {
  // Force Runtime Bundle text/json/js through Metro's asset pipeline so Expo can
  // read witness-exact bytes (parsed JSON require() would break digests; pyodide.js
  // is not Hermes-executable source).
  const normalized = moduleName.replace(/\\/g, "/");
  let rel = null;

  const markers = ["@/assets/runtime_bundle/", "assets/runtime_bundle/"];
  for (const marker of markers) {
    const idx = normalized.indexOf(marker);
    if (idx >= 0) {
      rel = normalized.slice(idx + marker.length);
      break;
    }
  }

  if (rel == null) {
    // Absolute Windows/Unix paths into AstroApp/assets/runtime_bundle/...
    const absMarker = "/assets/runtime_bundle/";
    const idx = normalized.toLowerCase().indexOf(absMarker);
    if (idx >= 0) {
      rel = normalized.slice(idx + absMarker.length);
    }
  }

  if (rel == null) {
    return null;
  }
  if (!/\.(json|sha256|wasm|zip|asset)$/i.test(rel)) {
    return null;
  }
  const abs = path.resolve(projectRoot, "assets", "runtime_bundle", rel);
  if (!fs.existsSync(abs)) {
    return null;
  }
  return { type: "assetFiles", filePaths: [abs] };
}

const expoResolveRequest = config.resolver.resolveRequest;
config.resolver.resolveRequest = (context, moduleName, platform) => {
  const monorepoHit = resolveMonorepoWasmImport(context, moduleName, platform);
  if (monorepoHit) {
    return monorepoHit;
  }

  if (OFFLINE_BUILD) {
    const stubRel = OFFLINE_STUBS[moduleName];
    if (stubRel) {
      return {
        type: "sourceFile",
        filePath: path.resolve(projectRoot, stubRel),
      };
    }
  }

  // Force Pyodide platform loaders away from Node (pathToFileURL dynamic import
  // is illegal under Metro static transform). Applies to both AstroApp junction
  // and bare wasm/ monorepo imports.
  const mobilePlatform = platform === "android" || platform === "ios";
  if (mobilePlatform) {
    const normalized = moduleName.replace(/\\/g, "/");
    if (
      /(^|[./])loadPyodide(\.node)?$/.test(normalized) ||
      normalized.endsWith("platform/loadPyodide") ||
      normalized.endsWith("platform/loadPyodide.node")
    ) {
      return {
        type: "sourceFile",
        filePath: path.join(pyodideBridgeLink, "platform", "loadPyodide.native.ts"),
      };
    }
    if (
      /(^|[./])mountCosmology(\.node)?$/.test(normalized) ||
      normalized.endsWith("mount/mountCosmology") ||
      normalized.endsWith("mount/mountCosmology.node")
    ) {
      return {
        type: "sourceFile",
        filePath: path.join(pyodideBridgeLink, "mount", "mountCosmology.native.ts"),
      };
    }
  }

  const bundleAsset = resolveRuntimeBundleAsset(moduleName);
  if (bundleAsset) {
    return bundleAsset;
  }

  // R-2 host scripts must be assets (not Hermes-evaluated JS source).
  if (mobilePlatform) {
    const normalized = moduleName.replace(/\\/g, "/");
    if (
      normalized.includes("mobile_runtime/host/host.js") ||
      normalized.endsWith("mobile_runtime/host/host.js")
    ) {
      const abs = path.resolve(projectRoot, "mobile_runtime/host/host.js");
      if (fs.existsSync(abs)) {
        return { type: "assetFiles", filePaths: [abs] };
      }
    }
  }

  // Stub only true Node builtins that Metro cannot provide on Hermes.
  // Do NOT stub bare `buffer` / `path` / `crypto` / `util` — those collide
  // with React Native / Expo polyfills and cause immediate process death.
  if (
    mobilePlatform &&
    (moduleName.startsWith("node:") ||
      moduleName === "fs" ||
      moduleName === "fs/promises" ||
      moduleName === "child_process")
  ) {
    return {
      type: "sourceFile",
      filePath: path.resolve(
        projectRoot,
        "src/runtime/bootstrap/nodeBuiltin.mobile.stub.js",
      ),
    };
  }

  if (expoResolveRequest) {
    return expoResolveRequest(context, moduleName, platform);
  }
  return metroResolve(context, moduleName, platform);
};

module.exports = config;
