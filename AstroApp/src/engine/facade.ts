import { queryEngine } from "@/platform/runtimeEntry";

export async function getCalendar() {
  return queryEngine("calendar.now");
}

export async function getHealth() {
  return queryEngine("health");
}

export async function getCosmologyLive(t?: number) {
  const resolvedT = t ?? (await getCalendar()).mayan_atomic_s;
  return queryEngine("cosmology.live", { t: resolvedT });
}

export async function apiGet<T>(op: string, params?: Record<string, unknown>): Promise<T> {
  return queryEngine<T>(op, params ?? {});
}
