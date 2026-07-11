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
  const platformSuffixes = platform ? [`.${platform}`, ""] : [""];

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

/** Present UAEC /assets/* contract on Metro dev server (parity with static export). */
attachUaecHostMiddleware(config, __dirname);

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

  if (expoResolveRequest) {
    return expoResolveRequest(context, moduleName, platform);
  }
  return metroResolve(context, moduleName, platform);
};

module.exports = config;
