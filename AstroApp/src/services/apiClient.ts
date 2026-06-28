/**
 * DEV MODE ONLY — HTTP client facade.
 * Release builds route through @/engine (embedded, no HTTP).
 */
export {
  getHealth,
  getObservatory,
  getCalendar,
  getCosmologyLive,
  apiGet,
  getApiBaseUrl,
} from "@/engine/facade";

export { getCachedResponse } from "@/engine/devTransport";
