/** Release stub — facadeDev must not be reachable in offline builds. */

export function getApiBaseUrl(): never {
  throw new Error("Dev facade unavailable in release builds");
}
