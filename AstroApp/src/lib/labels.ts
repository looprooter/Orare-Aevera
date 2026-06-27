const ZODIAC_SIGNS = [
  "Aries",
  "Taurus",
  "Gemini",
  "Cancer",
  "Leo",
  "Virgo",
  "Libra",
  "Scorpio",
  "Sagittarius",
  "Capricorn",
  "Aquarius",
  "Pisces",
];

function normalizeDegrees(angle: number): number {
  const a = angle % 360;
  return a < 0 ? a + 360 : a;
}

export function zodiacLabel(angleDeg: number): string {
  const normalized = normalizeDegrees(angleDeg);
  const signIdx = Math.floor(normalized / 30) % 12;
  const signDeg = normalized - signIdx * 30;
  return `${normalized.toFixed(3)}° ${ZODIAC_SIGNS[signIdx]} ${signDeg.toFixed(3)}°`;
}

/** Sign name only — for Observatory enrichment without duplicating numeric longitude. */
export function zodiacSignOnly(angleDeg: number): string {
  const normalized = normalizeDegrees(angleDeg);
  const signIdx = Math.floor(normalized / 30) % 12;
  return ZODIAC_SIGNS[signIdx];
}

export function moonPhaseName(phaseAngleDeg: number): string {
  const p = normalizeDegrees(phaseAngleDeg);
  if (p < 22.5 || p >= 337.5) return "New Moon";
  if (p < 67.5) return "Waxing Crescent";
  if (p < 112.5) return "First Quarter";
  if (p < 157.5) return "Waxing Gibbous";
  if (p < 202.5) return "Full Moon";
  if (p < 247.5) return "Waning Gibbous";
  if (p < 292.5) return "Last Quarter";
  return "Waning Crescent";
}
