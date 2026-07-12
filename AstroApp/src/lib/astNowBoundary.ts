/**
 * AST day-boundary scheduling helpers — presentation lifecycle only.
 * Boundary authority: Calendar day cell end_mayan_atomic_s (half-open SI day).
 * Does not invent midnights or recompute calendar science.
 */

import { mayanAtomicSecondsToDate } from "@/core/time/systemClock";
import { isTodayCellByOrdinal } from "@/lib/calendarPresentation";
import type { AstCalendarDate, CalendarMonthPanel } from "@/types/calendar";

/** Small skew past the half-open [start, end) edge so the engine has crossed the day. */
export const AST_DAY_BOUNDARY_SKEW_MS = 75;

/**
 * Locate today's cell on the authoritative month panel and return its day end
 * (mayan atomic seconds), or null if the panel does not contain today.
 */
export function findTodayDayEndMayanAtomic(
  panel: CalendarMonthPanel,
  ast: AstCalendarDate,
): number | null {
  for (const week of panel.lunar_weeks) {
    for (const day of week.days) {
      if (isTodayCellByOrdinal(day, panel, ast) && day.end_mayan_atomic_s != null) {
        return day.end_mayan_atomic_s;
      }
    }
  }
  return null;
}

/** Wall-clock ms until the given mayan-atomic boundary (floored at 0). */
export function msUntilMayanAtomicBoundary(
  endMayanAtomicS: number,
  nowMs: number = Date.now(),
): number {
  const endMs = mayanAtomicSecondsToDate(endMayanAtomicS).getTime();
  return Math.max(0, endMs - nowMs);
}

/**
 * Delay for a one-shot timer that fires just after the AST day ends.
 * Returns null when the end boundary is unavailable.
 */
export function msUntilAstDayRollover(
  endMayanAtomicS: number | null | undefined,
  nowMs: number = Date.now(),
): number | null {
  if (endMayanAtomicS == null || !Number.isFinite(endMayanAtomicS)) {
    return null;
  }
  return msUntilMayanAtomicBoundary(endMayanAtomicS, nowMs) + AST_DAY_BOUNDARY_SKEW_MS;
}
