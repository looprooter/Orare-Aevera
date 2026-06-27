import { getApiBaseUrl } from "@/lib/cosmicApi";

import type {
  CalendarMonthPanel,
  CalendarNavigateResponse,
  CalendarNowResponse,
  CalendarRegistrySummary,
  CalendarSnapshot,
} from "@/types/calendar";

const FETCH_TIMEOUT_MS = 15_000;

async function fetchCalendar(url: string): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
  try {
    return await fetch(url, {
      method: "GET",
      headers: { Accept: "application/json" },
      signal: controller.signal,
    });
  } catch (e) {
    if (e instanceof Error && e.name === "AbortError") {
      throw new Error(`Calendar API timed out: ${url}`);
    }
    throw e instanceof Error ? e : new Error(String(e));
  } finally {
    clearTimeout(timer);
  }
}

async function getJson<T>(path: string): Promise<T> {
  const url = `${getApiBaseUrl()}${path}`;
  const res = await fetchCalendar(url);
  if (!res.ok) {
    throw new Error(`Calendar API ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

export async function fetchCalendarSnapshot(t?: number): Promise<CalendarSnapshot> {
  const q = t === undefined ? "" : `?t=${encodeURIComponent(String(t))}`;
  return getJson(`/calendar/snapshot${q}`);
}

export async function fetchCalendarMonth(
  zodiacWindowIndex: number,
): Promise<CalendarMonthPanel> {
  return getJson(
    `/calendar/month?zodiac_window_index=${encodeURIComponent(String(zodiacWindowIndex))}`,
  );
}

export async function fetchCalendarMonthAt(t: number): Promise<CalendarMonthPanel> {
  return getJson(`/calendar/month?t=${encodeURIComponent(String(t))}`);
}

export async function fetchCalendarNow(): Promise<CalendarNowResponse> {
  return getJson("/calendar/now");
}

export async function navigateCalendarMonth(
  zodiacWindowIndex: number,
  direction: -1 | 1,
): Promise<CalendarNavigateResponse> {
  return getJson(
    `/calendar/navigate/month?zodiac_window_index=${zodiacWindowIndex}&direction=${direction}`,
  );
}

export async function navigateCalendarYear(
  zodiacWindowIndex: number,
  direction: -1 | 1,
): Promise<CalendarNavigateResponse> {
  return getJson(
    `/calendar/navigate/year?zodiac_window_index=${zodiacWindowIndex}&direction=${direction}`,
  );
}

export async function fetchCalendarRegistry(): Promise<CalendarRegistrySummary> {
  return getJson("/calendar/registry");
}
