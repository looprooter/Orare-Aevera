/** Observatory display formatting — presentation layer only; no numeric changes. */

const UNIT_SYMBOLS: Record<string, string> = {
  deg: "°",
  degrees: "°",
  degree: "°",
  "deg/day": "°/d",
  "deg/day²": "°/d²",
  arcsec: "″",
  arcseconds: "″",
  "arcsec/hour": "″/h",
  "arcsec/h": "″/h",
  arcmin: "′",
  arcminutes: "′",
  percent: "%",
  "%": "%",
  au: "AU",
  "au/day": "AU/d",
  km: "km",
  "km/s": "km/s",
  "km/day": "km/d",
  "million km": "Mkm",
  days: "d",
  day: "d",
  hours: "h",
  hour: "h",
  seconds: "s",
  second: "s",
  s: "s",
  rad: "rad",
  fraction: "",
};

function trimTrailingZeros(fractional: string): string {
  return fractional.replace(/(\.\d*?)0+$/, "$1").replace(/\.$/, "");
}

export function formatObservatoryUnit(unit?: string | null): string | null {
  if (!unit) return null;
  const trimmed = unit.trim();
  if (!trimmed) return null;
  const mapped = UNIT_SYMBOLS[trimmed.toLowerCase()];
  return mapped !== undefined ? mapped || null : trimmed;
}

/**
 * Format a number for Observatory UI: no scientific notation, grouping for large
 * magnitudes, expanded decimals for small magnitudes.
 */
export function formatObservatoryNumber(value: number, maxFractionDigits = 6): string {
  if (!Number.isFinite(value)) return "—";

  const sign = value < 0 ? "-" : "";
  const abs = Math.abs(value);

  if (abs === 0) return "0";

  if (abs >= 1000) {
    return (
      sign +
      abs.toLocaleString("en-US", {
        maximumFractionDigits: maxFractionDigits,
        minimumFractionDigits: 0,
        useGrouping: true,
      })
    );
  }

  if (abs >= 1) {
    const formatted = abs.toLocaleString("en-US", {
      maximumFractionDigits: maxFractionDigits,
      minimumFractionDigits: 0,
      useGrouping: true,
    });
    return sign + formatted;
  }

  if (abs >= 1e-4) {
    return sign + trimTrailingZeros(abs.toFixed(maxFractionDigits));
  }

  const log10 = Math.floor(Math.log10(abs));
  const decimals = Math.min(12, -log10 + maxFractionDigits - 1);
  return sign + trimTrailingZeros(abs.toFixed(decimals));
}

export function formatObservatoryValue(value: unknown, maxFractionDigits = 6): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (typeof value === "number") {
    return formatObservatoryNumber(value, maxFractionDigits);
  }
  return String(value);
}

export function formatObservatoryValueWithUnit(
  value: unknown,
  unit?: string | null,
  maxFractionDigits = 6,
): string {
  const base = formatObservatoryValue(value, maxFractionDigits);
  if (base === "—") return base;
  const symbol = formatObservatoryUnit(unit);
  if (!symbol) return base;
  return `${base}${symbol}`;
}
