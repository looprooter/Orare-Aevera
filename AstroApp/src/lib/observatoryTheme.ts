/** Shared Observatory visual hierarchy — presentation only. */

import { Platform } from "react-native";

export const OBS_ACCENT = "rgba(142, 200, 255, 0.72)";
export const OBS_ACCENT_STRONG = "rgba(94, 184, 255, 0.85)";
export const OBS_ACCENT_BG = "rgba(142, 200, 255, 0.06)";
export const OBS_ACCENT_BORDER = "rgba(142, 200, 255, 0.28)";
export const OBS_ACCENT_BORDER_OPEN = "rgba(142, 200, 255, 0.42)";
export const OBS_ACCENT_BORDER_HOVER = "rgba(142, 200, 255, 0.55)";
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

type PanelInteraction = {
  pressed?: boolean;
  hovered?: boolean;
};

function interactionGlow(interaction?: PanelInteraction): boolean {
  return Boolean(interaction?.pressed || interaction?.hovered);
}

/** Bordered panel styling for expandable sections (blue accent). */
export function panelBoxStyle(open: boolean, interaction?: PanelInteraction) {
  const glow = interactionGlow(interaction);
  const base = {
    backgroundColor: open ? OBS_ACCENT_BG_OPEN : OBS_ACCENT_BG,
    borderWidth: 1,
    borderColor: glow
      ? OBS_ACCENT_BORDER_HOVER
      : open
        ? OBS_ACCENT_BORDER_OPEN
        : OBS_ACCENT_BORDER,
    borderRadius: 8,
  };
  if (Platform.OS === "web" && glow) {
    return {
      ...base,
      boxShadow: "0 0 12px rgba(142, 200, 255, 0.22)",
    };
  }
  return base;
}

/** Static bordered container — same accent system, no expansion affordance. */
export function staticPanelBoxStyle(interaction?: PanelInteraction) {
  return panelBoxStyle(false, interaction);
}

/** @deprecated use panelBoxStyle */
export function sectionBoxStyle(open: boolean) {
  return panelBoxStyle(open);
}
