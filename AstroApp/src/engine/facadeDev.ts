/** Dev-only facade exports (HTTP transport). Not bundled in release builds. */

export {
  getCalendar,
  getHealth,
  getCosmologyLive,
  apiGet,
} from "@/engine/facade";

export { getApiBaseUrl } from "@/config/endpoints";
