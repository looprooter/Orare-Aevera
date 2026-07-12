/**
 * AST day-boundary scheduling helpers — presentation lifecycle only.
 * Run: npx tsx tests/test_ast_now_boundary.ts (from AstroApp/)
 */

import {
  AST_DAY_BOUNDARY_SKEW_MS,
  findTodayDayEndMayanAtomic,
  msUntilAstDayRollover,
  msUntilMayanAtomicBoundary,
} from "../src/lib/astNowBoundary";
import { MAYAN_EPOCH_MS } from "../src/core/time/systemClock";
import type { AstCalendarDate, CalendarMonthPanel } from "../src/types/calendar";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

function panelWithToday(end: number): CalendarMonthPanel {
  return {
    zodiac_window_index: 3,
    header: {
      calendar_solar_year_index: 12,
      solar_year_label: "Y12",
      month_number: 4,
      month_label: "M4",
      zodiac_sign: "Aries",
      zodiac_label: "Aries",
    },
    column_labels: [],
    lunar_weeks: [
      {
        week_index: 0,
        week_length: 1,
        days: [
          {
            day_ordinal: 7,
            start_mayan_atomic_s: end - 86400,
            end_mayan_atomic_s: end,
            calendar_solar_year_index: 12,
            zodiac_sign: "Aries",
            zodiac_window_index: 3,
            in_month: true,
            is_overflow: false,
          },
        ],
      },
    ],
    window: {
      cycle_index: 0,
      sign: "Aries",
      start_mayan_atomic_s: 0,
      end_mayan_atomic_s: end + 1,
      duration_days: 30,
    },
  };
}

const ast: AstCalendarDate = {
  day: 7,
  month: 4,
  year: 12,
  ordinal: 7,
  panel_index: 3,
};

function main(): void {
  const end = 400_000_000;
  assert(
    findTodayDayEndMayanAtomic(panelWithToday(end), ast) === end,
    "finds today's cell end_mayan_atomic_s",
  );
  assert(
    findTodayDayEndMayanAtomic(panelWithToday(end), { ...ast, day: 99 }) === null,
    "returns null when today is not on the panel",
  );

  const boundary = 500_000;
  const endMs = MAYAN_EPOCH_MS + boundary * 1000;
  const nowMs = endMs - 12_345;
  assert(msUntilMayanAtomicBoundary(boundary, nowMs) === 12_345, "ms until boundary");
  assert(
    msUntilAstDayRollover(boundary, nowMs) === 12_345 + AST_DAY_BOUNDARY_SKEW_MS,
    "rollover delay includes skew",
  );
  assert(msUntilAstDayRollover(null) === null, "null end → null delay");
  assert(msUntilMayanAtomicBoundary(boundary, endMs + 1000) === 0, "past boundary floors at 0");

  console.log("test_ast_now_boundary: OK");
}

main();
