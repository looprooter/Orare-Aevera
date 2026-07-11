/** Presentation helpers — format CalendarQueryAPI month panels for display. */

import { mayanAtomicSecondsToDate } from "@/core/time/systemClock";
import type {
  AstCalendarDate,
  CalendarDayCell,
  CalendarMonthPanel,
  CalendarRegistrySummary,
  CalendarRegistryWindow,
} from "@/types/calendar";

export type PanelHeaderDisplay = {
  solarYearLabel: string;
  monthLabel: string;
  zodiacLabel: string;
};

export function formatPanelHeader(panel: CalendarMonthPanel): PanelHeaderDisplay {
  return {
    solarYearLabel: panel.header.solar_year_label,
    monthLabel: panel.header.month_label,
    zodiacLabel: panel.header.zodiac_label,
  };
}

/**
 * Labels the indexer assigns only to lunar-week anchor days (spec Rule 3 / illumination col 1).
 * UI audit: lunar_week_index group boundaries are SWAS structural — not phase anchors.
 * Zodiac month day 1 can sit on a week boundary with a derived phase (e.g. Waning Gibbous);
 * only these four upstream labels warrant phase-anchor highlight.
 */
export const LUNAR_WEEK_ANCHOR_PHASE_LABELS = new Set([
  "New Moon",
  "First Quarter",
  "Full Moon",
  "Last Quarter",
]);

export function isLunarWeekAnchorPhase(label: string | null | undefined): boolean {
  if (!label) return false;
  const display = label.replace(/_/g, " ");
  return LUNAR_WEEK_ANCHOR_PHASE_LABELS.has(display);
}

/**
 * Ownership of the single "current day" highlight.
 *
 * `AstCalendarDate.ordinal` is day-of-month (alias of `day`), not a global
 * identity — comparing it alone highlights the same day number in every month.
 * Require year + month + day from the already-resolved AST date (Now path).
 */
export function isTodayCellByOrdinal(
  day: CalendarDayCell,
  panel: CalendarMonthPanel,
  ast: AstCalendarDate | null | undefined,
): boolean {
  if (ast == null || day.is_padding) return false;

  const dayNum = day.day_ordinal ?? day.day_index;
  if (dayNum == null || dayNum !== ast.day) return false;

  // Month: viewing panel must be the current AST month; cell must belong to it
  // (exclude overflow cells from adjacent months that share the same day number).
  if (ast.panel_index != null) {
    if (panel.zodiac_window_index !== ast.panel_index) return false;
    if (day.zodiac_window_index != null && day.zodiac_window_index !== ast.panel_index) {
      return false;
    }
  } else if (panel.header.month_number !== ast.month) {
    return false;
  }

  const yearIndex = day.calendar_solar_year_index ?? panel.header.calendar_solar_year_index;
  if (yearIndex != null && yearIndex !== ast.year) return false;

  return true;
}

/** UTC civil date from SI-day start (mayan_atomic_s on cell). */
export function formatUtcDateOnly(mayanAtomicS: number | null | undefined): string | null {
  if (mayanAtomicS == null) return null;
  const d = mayanAtomicSecondsToDate(mayanAtomicS);
  const y = d.getUTCFullYear();
  const m = (d.getUTCMonth() + 1).toString().padStart(2, "0");
  const day = d.getUTCDate().toString().padStart(2, "0");
  return `${y}-${m}-${day} UTC`;
}

/** UTC time from event-graph mayan_atomic_s — AST label is presentation-only. */
export function formatUtcTimeAstFromMayanAtomic(
  mayanAtomicS: number | null | undefined,
): string | null {
  if (mayanAtomicS == null) return null;
  return `${formatAstTimeUtc(mayanAtomicSecondsToDate(mayanAtomicS))} AST`;
}

/** UTC time portion — whole seconds only (Calendar human interface). */
export function formatAstTimeUtc(date: Date = new Date()): string {
  const h = date.getUTCHours().toString().padStart(2, "0");
  const m = date.getUTCMinutes().toString().padStart(2, "0");
  const s = date.getUTCSeconds().toString().padStart(2, "0");
  return `${h}:${m}:${s}`;
}

/** UTC 24h clock — AST label is presentation-only per Phase 17. */
export function formatAstClockUtc(date: Date = new Date()): string {
  return `${formatAstTimeUtc(date)} AST`;
}

/** AST calendar date (d/m/y) from canonical authority — no cell lookup. */
export function formatAstCalendarDateFromAuthority(
  ast: AstCalendarDate | null | undefined,
): string | null {
  if (ast == null) return null;
  return `${ast.day}/${ast.month}/${ast.year}`;
}

/** AST calendar date (d/m/y) for a mayan_atomic_s instant via canonical authority. */
export function formatAstCalendarDateOnly(
  ast: AstCalendarDate | null | undefined,
): string | null {
  return formatAstCalendarDateFromAuthority(ast);
}

/** UTC clock for a mayan_atomic_s instant — no suffix label. */
export function formatUtcClockFromMayanAtomic(
  mayanAtomicS: number | null | undefined,
): string | null {
  if (mayanAtomicS == null) return null;
  return formatAstTimeUtc(mayanAtomicSecondsToDate(mayanAtomicS));
}

/**
 * Single-line AST presentation: day/month/year hour:minute[:second[.fraction]].
 */
export function formatAstCalendarLine(
  mayanAtomicS: number | null | undefined,
  ast: AstCalendarDate | null | undefined,
): string | null {
  const datePart = formatAstCalendarDateOnly(ast);
  const timePart = formatUtcClockFromMayanAtomic(mayanAtomicS);
  if (datePart && timePart) return `${datePart} ${timePart}`;
  return datePart ?? timePart;
}

/** Current calendar date + UTC time, e.g. "12/4/4 14:32:10 AST". */
export function formatAstNowDateTime(
  ast: AstCalendarDate | null | undefined,
  utcDate: Date = new Date(),
): string {
  const timePart = formatAstTimeUtc(utcDate);
  const datePart = formatAstCalendarDateFromAuthority(ast);
  if (!datePart) {
    return `${timePart} AST`;
  }
  return `${datePart} ${timePart} AST`;
}

function capitalizeSign(sign: string): string {
  return sign.charAt(0).toUpperCase() + sign.slice(1).toLowerCase();
}

export function zodiacLabelForSign(sign: string): string {
  return `Zodiac ${capitalizeSign(sign)}`;
}

export function monthNumberForWindow(
  windows: CalendarRegistryWindow[],
  zodiacWindowIndex: number,
  calendarSolarYearIndex: number | null,
): number | null {
  const inYear = windows.filter(
    (w) => w.calendar_solar_year_index === calendarSolarYearIndex,
  );
  const idx = inYear.findIndex((w) => w.zodiac_window_index === zodiacWindowIndex);
  return idx >= 0 ? idx + 1 : null;
}

export function formatAstDate(
  day: CalendarDayCell,
  panel: CalendarMonthPanel,
  registry?: CalendarRegistrySummary | null,
): string {
  const dayNum = day.day_ordinal ?? day.day_index;
  const yearIndex = day.calendar_solar_year_index ?? panel.header.calendar_solar_year_index;

  let monthNum: number | null = null;
  if (day.zodiac_window_index === panel.zodiac_window_index) {
    monthNum = panel.header.month_number;
  } else if (registry && day.zodiac_window_index != null) {
    monthNum = monthNumberForWindow(
      registry.zodiac_windows,
      day.zodiac_window_index,
      yearIndex,
    );
  }

  const d = dayNum != null ? String(dayNum) : "—";
  const m = monthNum != null ? String(monthNum) : "—";
  const y = yearIndex != null ? String(yearIndex) : "—";
  return `${d}/${m}/${y} AST`;
}

export function formatLunarPhaseDisplay(label: string | null | undefined): string | null {
  if (!label) return null;
  return label.replace(/_/g, " ");
}

export function uniqueSolarYears(registry: CalendarRegistrySummary): number[] {
  const years = new Set<number>();
  for (const w of registry.zodiac_windows) {
    if (w.calendar_solar_year_index != null) {
      years.add(w.calendar_solar_year_index);
    }
  }
  return [...years].sort((a, b) => a - b);
}

export function firstWindowInYear(
  registry: CalendarRegistrySummary,
  calendarSolarYearIndex: number,
): number | null {
  for (const w of registry.zodiac_windows) {
    if (w.calendar_solar_year_index === calendarSolarYearIndex) {
      return w.zodiac_window_index;
    }
  }
  return null;
}

export function windowsInYear(
  registry: CalendarRegistrySummary,
  calendarSolarYearIndex: number,
): CalendarRegistryWindow[] {
  return registry.zodiac_windows.filter(
    (w) => w.calendar_solar_year_index === calendarSolarYearIndex,
  );
}
