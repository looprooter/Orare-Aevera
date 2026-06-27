import { ObservatoryAccordion } from "@/components/ObservatoryAccordion";
import { ObservatoryDataTree } from "@/components/ObservatoryDataTree";
import type { FieldMetadata } from "@/types/fieldMetadata";

export type DeveloperSections = Record<string, unknown>;

const DEVELOPER_SECTIONS: Array<{
  key: string;
  title: string;
}> = [
  { key: "live_time", title: "Live Time" },
  { key: "diagnostics", title: "Diagnostics & Validation" },
  { key: "heliocentric_states", title: "Heliocentric States" },
  { key: "geocentric_states", title: "Geocentric States" },
  { key: "lunar_metrics", title: "Lunar Metrics" },
  { key: "planetary_motion", title: "Planetary Motion" },
  { key: "aspects_and_separations", title: "Planetary Aspects & Separations" },
  { key: "eclipse_screening", title: "Eclipse Screening" },
  { key: "orbital_metrics", title: "Orbital Metrics" },
  { key: "earth_orientation", title: "Earth Orientation" },
  { key: "barycentric_systems", title: "Barycentric Systems" },
];

type Props = {
  sections: DeveloperSections;
  fieldMetadata?: Record<string, FieldMetadata>;
};

export function DeveloperPlatform({ sections, fieldMetadata }: Props) {
  const defaults = (sections.section_defaults ?? {}) as Record<string, boolean>;

  return (
    <>
      {DEVELOPER_SECTIONS.map(({ key, title }) =>
        sections[key] !== undefined ? (
          <ObservatoryAccordion
            key={key}
            title={title}
            defaultOpen={defaults[key] ?? false}
          >
            <ObservatoryDataTree data={sections[key]} fieldMetadata={fieldMetadata} />
          </ObservatoryAccordion>
        ) : null,
      )}
    </>
  );
}
