import { getEngine } from "@/engine/core";

export async function getObservatory(t?: number) {
  return getEngine().getObservatory(t);
}

export async function getCalendar() {
  return getEngine().getCalendar();
}

export async function getHealth() {
  return getEngine().getHealth();
}

export async function getCosmologyLive(t?: number) {
  return getEngine().getCosmologyLive(t);
}

export async function apiGet<T>(op: string, params?: Record<string, unknown>): Promise<T> {
  return getEngine().apiGet<T>(op, params);
}

export { getApiBaseUrl } from "@/config/endpoints";
