/** @type {import('expo/metro-config').MetroConfig} */
const { getDefaultConfig } = require("expo/metro-config");
const { resolve: metroResolve } = require("metro-resolver");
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

const config = getDefaultConfig(__dirname);
config.resolver.assetExts.push("wasm");

/** Present UAEC /assets/* contract on Metro dev server (parity with static export). */
attachUaecHostMiddleware(config, __dirname);

if (OFFLINE_BUILD) {
  const originalResolveRequest = config.resolver.resolveRequest;
  config.resolver.resolveRequest = (context, moduleName, platform) => {
    const stubRel = OFFLINE_STUBS[moduleName];
    if (stubRel) {
      return {
        type: "sourceFile",
        filePath: path.resolve(__dirname, stubRel),
      };
    }
    if (originalResolveRequest) {
      return originalResolveRequest(context, moduleName, platform);
    }
    return metroResolve(context, moduleName, platform);
  };
}

module.exports = config;
