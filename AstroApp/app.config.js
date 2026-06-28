/** Loads .env into Expo config (restart Metro after changing .env). */
module.exports = ({ config }) => {
  const runtimeMode = process.env.EXPO_PUBLIC_RUNTIME_MODE ?? "dev";
  const offline = runtimeMode === "release" || runtimeMode === "wasm";

  return {
    ...config,
    extra: {
      ...config.extra,
      runtimeMode,
      apiUrl: offline
        ? null
        : (process.env.EXPO_PUBLIC_API_URL ??
          process.env.EXPO_PUBLIC_COSMIC_API_URL ??
          null),
      cosmicApiUrl: offline
        ? null
        : (process.env.EXPO_PUBLIC_COSMIC_API_URL ??
          process.env.EXPO_PUBLIC_API_URL ??
          null),
    },
  };
};
