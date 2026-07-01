import { getEngine } from "@/engine/core";

/** Deterministic cosmology state at Mayan atomic time *t*. */
export async function getCosmologyState(t?: number) {
  return getEngine().apiGet<Record<string, unknown>>("cosmology.state", {
    ...(t !== undefined ? { t } : {}),
  });
}

/** Live cosmology pipeline (View Model) — Observatory data source. */
export async function getCosmologyLive(t?: number) {
  return getEngine().getCosmologyLive(t);
}

/** Primary calendar state — engine calendar.now or snapshot at *t*. */
export async function getCalendarState(t?: number) {
  if (t === undefined) {
    return getEngine().getCalendar();
  }
  return getEngine().apiGet("calendar.snapshot", { t });
}

/** Zodiac month panel at Mayan atomic time *t*. */
export async function getZodiacState(t: number) {
  return getEngine().apiGet("calendar.zodiac", { t });
}
