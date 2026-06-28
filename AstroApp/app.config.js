/** Loads .env into Expo config (restart Metro after changing .env). */
module.exports = ({ config }) => ({
  ...config,
  extra: {
    ...config.extra,
    runtimeMode: process.env.EXPO_PUBLIC_RUNTIME_MODE ?? "dev",
    apiUrl:
      process.env.EXPO_PUBLIC_RUNTIME_MODE === "release"
        ? null
        : (process.env.EXPO_PUBLIC_API_URL ??
          process.env.EXPO_PUBLIC_COSMIC_API_URL ??
          null),
    cosmicApiUrl:
      process.env.EXPO_PUBLIC_RUNTIME_MODE === "release"
        ? null
        : (process.env.EXPO_PUBLIC_COSMIC_API_URL ??
          process.env.EXPO_PUBLIC_API_URL ??
          null),
  },
});
