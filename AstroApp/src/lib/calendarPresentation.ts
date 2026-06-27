/** Presentation helpers — format CalendarQueryAPI month panels for display. */

import type {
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

export function isCurrentDayCell(day: CalendarDayCell, mayanAtomicS: number | null): boolean {
  if (mayanAtomicS == null || day.start_mayan_atomic_s == null || day.end_mayan_atomic_s == null) {
    return false;
  }
  return mayanAtomicS >= day.start_mayan_atomic_s && mayanAtomicS < day.end_mayan_atomic_s;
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

export function findNowDayCell(
  panel: CalendarMonthPanel,
  mayanAtomicS: number,
): CalendarDayCell | null {
  for (const week of panel.lunar_weeks) {
    for (const day of week.days) {
      if (isCurrentDayCell(day, mayanAtomicS)) {
        return day;
      }
    }
  }
  return null;
}

/** Mayan epoch anchor — matches COSMOLOGY.utils.constants.MAYAN_EPOCH (UTC). */
const MAYAN_EPOCH_MS = Date.UTC(2012, 11, 21, 11, 11, 37, 0);

export function mayanAtomicSecondsToDate(mayanAtomicS: number): Date {
  return new Date(MAYAN_EPOCH_MS + mayanAtomicS * 1000);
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

/**
 * AST calendar date (d/m/y) for a mayan_atomic_s instant — no suffix label.
 * Requires month panel from CalendarQueryAPI at the same instant.
 */
export function formatAstCalendarDateOnly(
  mayanAtomicS: number | null | undefined,
  panel: CalendarMonthPanel | null,
  registry?: CalendarRegistrySummary | null,
): string | null {
  if (mayanAtomicS == null || panel == null) return null;
  const cell = findNowDayCell(panel, mayanAtomicS);
  if (cell == null) return null;
  return formatAstDate(cell, panel, registry).replace(/ AST$/, "");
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
  panel: CalendarMonthPanel | null,
  registry?: CalendarRegistrySummary | null,
): string | null {
  const datePart = formatAstCalendarDateOnly(mayanAtomicS, panel, registry);
  const timePart = formatUtcClockFromMayanAtomic(mayanAtomicS);
  if (datePart && timePart) return `${datePart} ${timePart}`;
  return datePart ?? timePart;
}

/** Current calendar date + UTC time, e.g. "12/4/4 14:32:10 AST". */
export function formatAstNowDateTime(
  mayanAtomicS: number | null,
  nowPanel: CalendarMonthPanel | null,
  registry: CalendarRegistrySummary | null | undefined,
  utcDate: Date = new Date(),
): string {
  const timePart = formatAstTimeUtc(utcDate);
  if (mayanAtomicS == null || nowPanel == null) {
    return `${timePart} AST`;
  }
  const cell = findNowDayCell(nowPanel, mayanAtomicS);
  if (cell == null) {
    return `${timePart} AST`;
  }
  const datePart = formatAstDate(cell, nowPanel, registry).replace(/ AST$/, "");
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