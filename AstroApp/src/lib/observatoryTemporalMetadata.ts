/**
 * Static temporal field metadata fallbacks — presentation only (Phase 17H.D.3).
 *
 * Ensures Observatory info icons resolve when the metadata registry is stale or
 * unavailable. Keys must match field_registry.py exactly.
 */

import type { FieldMetadata } from "@/types/fieldMetadata";

export const OBSERVATORY_TEMPORAL_FIELD_IDS = {
  astOracleTime: "ast_oracle_time",
  utcIso: "utc_iso",
  julianDate: "julian_date",
} as const;

const FALLBACKS: Record<string, FieldMetadata> = {
  ast_oracle_time: {
    id: "ast_oracle_time",
    label: "ast_oracle_time",
    description:
      "Aevaran calendar date and clock representation derived from the current Mayan Atomic instant.",
    unit: null,
    canonical_source: null,
    family: "time",
    category: "time",
    layer: "view_model",
    is_human_scale: false,
    is_canonical: false,
    visible_in: ["developer", "astronomy", "astrology"],
    short_description: "AST (Aevaran Calendar Time)",
    interpretation:
      "Provides the current moment expressed within the Aevaran calendar system while remaining synchronized with UTC.",
    examples: ["30/3/14 04:16:08", "30/3/14 04:16:08.317"],
    related_fields: ["ast_mayan_atomic_s", "utc_iso", "julian_date"],
    display_priority: 782,
  },
  utc_iso: {
    id: "utc_iso",
    label: "utc_iso",
    description:
      "International civil time standard used as the basis for modern clocks and astronomical timestamps.",
    unit: null,
    canonical_source: null,
    family: "time",
    category: "time",
    layer: "direct",
    is_human_scale: false,
    is_canonical: false,
    visible_in: ["developer", "astronomy", "astrology"],
    short_description: "Coordinated Universal Time",
    interpretation:
      "Represents Earth's globally coordinated clock independent of local time zones.",
    examples: ["2026-06-19 14:23:08", "2026-06-19 14:23:08.317"],
    related_fields: ["ast_oracle_time", "julian_date", "ast_mayan_atomic_s"],
    display_priority: 783,
  },
  julian_date: {
    id: "julian_date",
    label: "julian_date",
    description:
      "Continuous count of days and fractions of days elapsed since the beginning of the Julian Period.",
    unit: "JD",
    canonical_source: null,
    family: "time",
    category: "time",
    layer: "direct",
    is_human_scale: false,
    is_canonical: true,
    visible_in: ["developer", "astronomy", "astrology"],
    short_description: "Julian Date",
    interpretation:
      "Astronomers use Julian Date because it provides a single uninterrupted time axis for calculations and ephemerides.",
    examples: ["2461205.0994"],
    related_fields: ["utc_iso", "tt_seconds_since_j2000", "ast_mayan_atomic_s"],
    display_priority: 784,
  },
};

export function resolveObservatoryFieldMetadata(
  fieldId: string,
  registry?: Record<string, FieldMetadata>,
): FieldMetadata | null {
  return registry?.[fieldId] ?? FALLBACKS[fieldId] ?? null;
}
