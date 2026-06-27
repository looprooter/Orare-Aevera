/** Shared Observatory visual hierarchy — presentation only. */

export const OBS_ACCENT = "rgba(142, 200, 255, 0.72)";
export const OBS_ACCENT_STRONG = "rgba(94, 184, 255, 0.85)";
export const OBS_ACCENT_BG = "rgba(142, 200, 255, 0.06)";
export const OBS_ACCENT_BORDER = "rgba(142, 200, 255, 0.28)";
export const OBS_ACCENT_BORDER_OPEN = "rgba(142, 200, 255, 0.42)";
export const OBS_ACCENT_BG_OPEN = "rgba(142, 200, 255, 0.1)";

export const OBS_LABEL = "#888";
export const OBS_VALUE = "#e0e0e0";

/** Panel > Planet > Section > Variable */
export const OBS_TYPO = {
  panel: {
    fontSize: 17,
    fontWeight: "700" as const,
    letterSpacing: 0.5,
  },
  planet: {
    fontSize: 16,
    fontWeight: "600" as const,
    letterSpacing: 0.3,
  },
  section: {
    fontSize: 15,
    fontWeight: "600" as const,
    letterSpacing: 0.3,
  },
  subSection: {
    fontSize: 14,
    fontWeight: "600" as const,
    letterSpacing: 0.2,
  },
  variable: {
    fontSize: 13,
    fontWeight: "400" as const,
  },
  value: {
    fontSize: 13,
    fontWeight: "400" as const,
  },
};

export function sectionBoxStyle(open: boolean) {
  return {
    backgroundColor: open ? OBS_ACCENT_BG_OPEN : OBS_ACCENT_BG,
    borderWidth: 1,
    borderColor: open ? OBS_ACCENT_BORDER_OPEN : OBS_ACCENT_BORDER,
    borderRadius: 8,
  };
}
