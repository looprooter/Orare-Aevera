/** Loads .env into Expo config (restart Metro after changing .env). */
module.exports = ({ config }) => ({
  ...config,
  extra: {
    ...config.extra,
    cosmicApiUrl: process.env.EXPO_PUBLIC_COSMIC_API_URL ?? null,
  },
});
