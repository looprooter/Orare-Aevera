import { apiGet, getCalendar, getCosmologyLive } from "@/engine/facade";

import type {
  AstCalendarDate,
  CalendarMonthPanel,
  CalendarNavigateResponse,
  CalendarNowResponse,
  CalendarRegistrySummary,
  CalendarSnapshot,
} from "@/types/calendar";

export async function fetchAstCalendarAt(t?: number): Promise<AstCalendarDate> {
  return apiGet<AstCalendarDate>("calendar.ast", t === undefined ? {} : { t });
}

export async function fetchCalendarSnapshot(t?: number): Promise<CalendarSnapshot> {
  return apiGet<CalendarSnapshot>("calendar.snapshot", t === undefined ? {} : { t });
}

export async function fetchCalendarMonth(
  zodiacWindowIndex: number,
): Promise<CalendarMonthPanel> {
  return apiGet<CalendarMonthPanel>("calendar.month", {
    zodiac_window_index: zodiacWindowIndex,
  });
}

export async function fetchCalendarMonthAt(t: number): Promise<CalendarMonthPanel> {
  return apiGet<CalendarMonthPanel>("calendar.month", { t });
}

export async function fetchCalendarNow(): Promise<CalendarNowResponse> {
  return getCalendar();
}

export async function navigateCalendarMonth(
  zodiacWindowIndex: number,
  direction: -1 | 1,
): Promise<CalendarNavigateResponse> {
  return apiGet<CalendarNavigateResponse>("calendar.navigate.month", {
    zodiac_window_index: zodiacWindowIndex,
    direction,
  });
}

export async function navigateCalendarYear(
  zodiacWindowIndex: number,
  direction: -1 | 1,
): Promise<CalendarNavigateResponse> {
  return apiGet<CalendarNavigateResponse>("calendar.navigate.year", {
    zodiac_window_index: zodiacWindowIndex,
    direction,
  });
}

export async function fetchCalendarRegistry(): Promise<CalendarRegistrySummary> {
  return apiGet<CalendarRegistrySummary>("calendar.registry");
}
