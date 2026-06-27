/**
 * Observatory temporal presentation — independent of Calendar UI (Phase 17H.D.4).
 *
 * AST date: ast_oracle_calendar from each /cosmology/live snapshot (~5s refresh).
 * AST clock: formatAstClock(ast_mayan_atomic_s) — same snapshot cadence, ms precision.
 */

/** Mayan epoch anchor — matches COSMOLOGY.utils.constants.MAYAN_EPOCH (UTC). */
const MAYAN_EPOCH_MS = Date.UTC(2012, 11, 21, 11, 11, 37, 0);

export type AstOracleCalendar = {
  day: number;
  month: number;
  year: number;
};

export function mayanAtomicSecondsToDate(mayanAtomicS: number): Date {
  return new Date(MAYAN_EPOCH_MS + mayanAtomicS * 1000);
}

/** Observatory UTC clock — preserves fractional seconds. */
export function formatAstClock(mayanAtomicS: number): string {
  const date = mayanAtomicSecondsToDate(mayanAtomicS);
  const h = date.getUTCHours().toString().padStart(2, "0");
  const m = date.getUTCMinutes().toString().padStart(2, "0");
  const s = date.getUTCSeconds().toString().padStart(2, "0");
  const ms = date.getUTCMilliseconds();
  if (ms === 0) return `${h}:${m}:${s}`;
  const fraction = (ms / 1000).toFixed(3).slice(1).replace(/0+$/, "");
  return `${h}:${m}:${s}${fraction}`;
}

/** Aevaran calendar date (d/m/y) from bundled view-model components. */
export function computeAstCalendarDate(
  calendar: AstOracleCalendar | null | undefined,
): string | null {
  if (calendar == null) return null;
  return `${calendar.day}/${calendar.month}/${calendar.year}`;
}

/** Single-line AST: day/month/year hour:minute[:second[.fraction]]. */
export function formatAstCalendarLine(
  mayanAtomicS: number | null | undefined,
  calendar: AstOracleCalendar | null | undefined,
): string | null {
  if (mayanAtomicS == null) return null;
  return formatAstDisplay(calendar, mayanAtomicS);
}

/**
 * Observatory AST row — date from snapshot calendar, clock from live Mayan Atomic.
 * Example: 30/3/14 04:16:08.317
 */
export function formatAstDisplay(
  calendar: AstOracleCalendar | null | undefined,
  mayanAtomicS: number,
): string {
  const datePart = computeAstCalendarDate(calendar);
  const timePart = formatAstClock(mayanAtomicS);
  if (datePart) return `${datePart} ${timePart}`;
  return timePart;
}

/**
 * Astronomy UTC presentation — strip timezone suffix; preserve fractional seconds.
 */
export function formatUtcIsoForAstronomy(utcIso: string | null | undefined): string | null {
  if (!utcIso) return null;
  const match = utcIso.match(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2}(?:\.\d+)?)/);
  if (match) return `${match[1]} ${match[2]}`;
  return utcIso;
}

export function parseAstOracleCalendar(raw: unknown): AstOracleCalendar | null {
  if (raw == null || typeof raw !== "object") return null;
  const obj = raw as Record<string, unknown>;
  const day = obj.day;
  const month = obj.month;
  const year = obj.year;
  if (
    typeof day === "number" &&
    typeof month === "number" &&
    typeof year === "number" &&
    Number.isFinite(day) &&
    Number.isFinite(month) &&
    Number.isFinite(year)
  ) {
    return { day, month, year };
  }
  return null;
}
