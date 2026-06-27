import { StyleSheet, Text, View } from "react-native";

import { ObservatoryAccordion } from "@/components/ObservatoryAccordion";
import { AstronomyFieldRow } from "@/components/observatory/AstronomyFieldRow";
import { MayanAtomicPanel } from "@/components/observatory/MayanAtomicPanel";
import {
  getAstronomyGroupDisplayName,
  getAspectDisplayName,
  resolveAspectRegistryFieldId,
} from "@/lib/astronomyDisplayNames";
import {
  getAevaraDeepSectionStyle,
  getAevaraSectionLevelStyle,
  resolveAevaraTooltip,
} from "@/lib/presentation/aevaraPresentationContract";
import type { FieldMetadata } from "@/types/fieldMetadata";

type AspectRow = {
  body_a: string;
  body_b: string;
  type: string;
  separation: string;
  closeness: string;
  exact?: boolean;
  applying?: boolean | null;
  separating?: boolean | null;
  orb_deg?: number;
};

type LunarModule = {
  geocentric_frame?: Record<string, unknown>;
  heliocentric_frame?: Record<string, unknown>;
};

type AstronomyPlatformData = {
  platform: string;
  phase?: string;
  mayan_atomic?: Record<string, unknown>;
  heliocentric?: { bodies?: Record<string, Record<string, unknown>> };
  geocentric?: { bodies?: Record<string, Record<string, unknown>> };
  lunar?: LunarModule;
  aspects?: {
    relationships?: AspectRow[];
    exact_now?: AspectRow[];
  };
  earth_orientation?: Record<string, unknown>;
  section_defaults?: Record<string, boolean>;
};

type Props = {
  platform: AstronomyPlatformData;
  fieldMetadata?: Record<string, FieldMetadata>;
  bannerTitle?: string;
  bannerText?: string;
};

type TreeContext = {
  sectionKey?: string;
  groupKey?: string;
};

const BODY_ORDER = [
  "sun",
  "mercury",
  "venus",
  "earth",
  "mars",
  "jupiter",
  "saturn",
  "uranus",
  "neptune",
];

const EARTH_ORIENTATION_ORDER = [
  "obliquity",
  "nutation",
  "precession",
  "iau_precession_angles",
  "sidereal_reference_frames",
] as const;

const SIDEREAL_FRAME_ORDER = [
  "fagan_bradley",
  "lahiri",
  "raman",
  "krishnamurti",
  "yukteswar",
] as const;

function titleCase(name: string): string {
  return name.charAt(0).toUpperCase() + name.slice(1);
}

function isPlainObject(v: unknown): v is Record<string, unknown> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

function sectionTitleStyle(depth: number) {
  if (depth === 0) return styles.sectionHeader;
  if (depth === 1) return styles.subSectionHeader;
  return styles.deepSectionHeader;
}

function renderConceptTree(
  data: Record<string, unknown>,
  fieldMetadata: Record<string, FieldMetadata> | undefined,
  context: TreeContext,
  depth = 0,
) {
  return Object.entries(data).map(([key, value]) => {
    if (isPlainObject(value)) {
      return (
        <View
          key={`${context.sectionKey ?? ""}.${context.groupKey ?? ""}.${key}`}
          style={depth === 0 ? styles.sectionBlock : styles.nestedBlock}
        >
          <Text style={sectionTitleStyle(depth)}>
            {getAstronomyGroupDisplayName(key, context.sectionKey)}
          </Text>
          {renderConceptTree(value, fieldMetadata, {
            sectionKey: context.sectionKey,
            groupKey: key,
          }, depth + 1)}
        </View>
      );
    }
    return (
      <AstronomyFieldRow
        key={`${context.sectionKey ?? ""}.${context.groupKey ?? ""}.${key}`}
        fieldId={key}
        value={value}
        groupKey={context.groupKey}
        sectionKey={context.sectionKey}
        fieldMetadata={fieldMetadata}
        useFriendlyLabels
      />
    );
  });
}

function renderSiderealReferenceFrames(
  frames: Record<string, unknown>,
  fieldMetadata: Record<string, FieldMetadata> | undefined,
) {
  const ordered = [
    ...SIDEREAL_FRAME_ORDER.filter((id) => id in frames),
    ...Object.keys(frames).filter((id) => !SIDEREAL_FRAME_ORDER.includes(id as typeof SIDEREAL_FRAME_ORDER[number])),
  ];

  return (
    <View style={styles.sectionBlock}>
      <Text style={styles.sectionHeader}>Sidereal Reference Frames</Text>
      {ordered.map((frameId) => {
        const frame = frames[frameId];
        if (!isPlainObject(frame)) return null;
        return (
          <View key={frameId} style={styles.nestedBlock}>
            <Text style={styles.subSectionHeader}>
              {getAstronomyGroupDisplayName(frameId, "earth_orientation")}
            </Text>
            {renderConceptTree(frame, fieldMetadata, {
              sectionKey: "earth_orientation",
              groupKey: frameId,
            }, 2)}
          </View>
        );
      })}
    </View>
  );
}

function renderEarthOrientation(
  data: Record<string, unknown>,
  fieldMetadata: Record<string, FieldMetadata> | undefined,
) {
  const ordered = [
    ...EARTH_ORIENTATION_ORDER.filter((key) => key in data),
    ...Object.keys(data).filter((key) => !EARTH_ORIENTATION_ORDER.includes(key as typeof EARTH_ORIENTATION_ORDER[number])),
  ];

  return ordered.map((groupKey) => {
    const value = data[groupKey];
    if (groupKey === "sidereal_reference_frames" && isPlainObject(value)) {
      return (
        <View key={groupKey}>
          {renderSiderealReferenceFrames(value, fieldMetadata)}
        </View>
      );
    }
    if (isPlainObject(value)) {
      return (
        <View key={groupKey} style={styles.sectionBlock}>
          <Text style={styles.sectionHeader}>
            {getAstronomyGroupDisplayName(groupKey, "earth_orientation")}
          </Text>
          {renderConceptTree(value, fieldMetadata, {
            sectionKey: "earth_orientation",
            groupKey,
          }, 1)}
        </View>
      );
    }
    return (
      <AstronomyFieldRow
        key={groupKey}
        fieldId={groupKey}
        value={value}
        sectionKey="earth_orientation"
        fieldMetadata={fieldMetadata}
        useFriendlyLabels
      />
    );
  });
}

function renderBodies(
  bodies: Record<string, Record<string, unknown>>,
  fieldMetadata: Record<string, FieldMetadata> | undefined,
  sectionKey: string,
) {
  const names = [
    ...BODY_ORDER.filter((n) => n in bodies),
    ...Object.keys(bodies).filter((n) => !BODY_ORDER.includes(n)),
  ];
  return names.map((name) => (
    <View key={name} style={styles.bodyBlock}>
      <Text style={styles.bodyTitle}>{titleCase(name)}</Text>
      {renderConceptTree(bodies[name], fieldMetadata, { sectionKey }, 0)}
    </View>
  ));
}

function renderLunarModule(
  lunar: LunarModule,
  fieldMetadata: Record<string, FieldMetadata> | undefined,
) {
  const geo = lunar.geocentric_frame;
  const helio = lunar.heliocentric_frame;
  return (
    <>
      {geo && Object.keys(geo).length > 0 ? (
        <View style={styles.frameBlock}>
          <Text style={styles.frameTitle}>Geocentric Frame</Text>
          {renderConceptTree(geo, fieldMetadata, { sectionKey: "lunar" }, 0)}
        </View>
      ) : null}
      {helio && Object.keys(helio).length > 0 ? (
        <View style={styles.frameBlock}>
          <Text style={styles.frameTitle}>Heliocentric Frame</Text>
          {renderConceptTree(helio, fieldMetadata, { sectionKey: "lunar" }, 0)}
        </View>
      ) : null}
    </>
  );
}

function renderAspectList(
  aspects: AspectRow[],
  fieldMetadata: Record<string, FieldMetadata> | undefined,
) {
  const aspectKeys = [
    "type",
    "separation",
    "closeness",
    "orb_deg",
    "exact",
    "applying",
    "separating",
  ] as const;

  return aspects.map((aspect, i) => (
    <View key={`${aspect.body_a}-${aspect.body_b}-${i}`} style={styles.aspectBlock}>
      <Text style={styles.aspectTitle}>
        {titleCase(aspect.body_a)} — {titleCase(aspect.body_b)}
      </Text>
      {aspectKeys.map((key) => {
        const value = aspect[key];
        if (value === undefined || value === null) return null;
        const registryId = resolveAspectRegistryFieldId(key, value);
        const tooltip = resolveAevaraTooltip(registryId, fieldMetadata);
        return (
          <AstronomyFieldRow
            key={key}
            fieldId={key}
            value={value}
            displayLabel={getAspectDisplayName(key)}
            fieldMetadata={fieldMetadata}
            registryFieldId={registryId}
            tooltipOverride={tooltip}
            useFriendlyLabels
          />
        );
      })}
    </View>
  ));
}

export function AstronomyPlatform({
  platform,
  fieldMetadata,
  bannerTitle = "Astronomy",
  bannerText = "Astronomy Interface — a full astronomy display",
}: Props) {
  const defaults = platform.section_defaults ?? {};
  const helioBodies = platform.heliocentric?.bodies ?? {};
  const geoBodies = platform.geocentric?.bodies ?? {};

  return (
    <>
      <View style={styles.banner}>
        <Text style={styles.bannerTitle}>{bannerTitle}</Text>
        <Text style={styles.bannerText}>{bannerText}</Text>
      </View>

      {platform.mayan_atomic ? (
        <ObservatoryAccordion
          title="Mayan Atomic"
          defaultOpen={defaults.mayan_atomic ?? false}
        >
          <MayanAtomicPanel data={platform.mayan_atomic} fieldMetadata={fieldMetadata} />
        </ObservatoryAccordion>
      ) : null}

      {Object.keys(helioBodies).length > 0 ? (
        <ObservatoryAccordion title="Heliocentric" defaultOpen={defaults.heliocentric ?? false}>
          {renderBodies(helioBodies, fieldMetadata, "heliocentric")}
        </ObservatoryAccordion>
      ) : null}

      {Object.keys(geoBodies).length > 0 ? (
        <ObservatoryAccordion title="Geocentric" defaultOpen={defaults.geocentric ?? false}>
          {renderBodies(geoBodies, fieldMetadata, "geocentric")}
        </ObservatoryAccordion>
      ) : null}

      {platform.lunar &&
      ((platform.lunar.geocentric_frame &&
        Object.keys(platform.lunar.geocentric_frame).length > 0) ||
        (platform.lunar.heliocentric_frame &&
          Object.keys(platform.lunar.heliocentric_frame).length > 0)) ? (
        <ObservatoryAccordion title="Lunar" defaultOpen={defaults.lunar ?? false}>
          {renderLunarModule(platform.lunar, fieldMetadata)}
        </ObservatoryAccordion>
      ) : null}

      {platform.aspects ? (
        <ObservatoryAccordion title="Aspects" defaultOpen={defaults.aspects ?? false}>
          {platform.aspects.exact_now && platform.aspects.exact_now.length > 0 ? (
            <View style={styles.aspectSection}>
              <Text style={styles.sectionHeader}>Exact now</Text>
              {renderAspectList(platform.aspects.exact_now, fieldMetadata)}
            </View>
          ) : null}
          {platform.aspects.relationships && platform.aspects.relationships.length > 0 ? (
            <View style={styles.aspectSection}>
              <Text style={styles.sectionHeader}>Relationships</Text>
              {renderAspectList(platform.aspects.relationships, fieldMetadata)}
            </View>
          ) : null}
        </ObservatoryAccordion>
      ) : null}

      {platform.earth_orientation && Object.keys(platform.earth_orientation).length > 0 ? (
        <ObservatoryAccordion
          title="Earth Orientation"
          defaultOpen={defaults.earth_orientation ?? false}
        >
          {renderEarthOrientation(platform.earth_orientation, fieldMetadata)}
        </ObservatoryAccordion>
      ) : null}
    </>
  );
}

const styles = StyleSheet.create({
  banner: {
    marginBottom: 12,
    padding: 12,
    borderRadius: 6,
    backgroundColor: "#050505",
  },
  bannerTitle: {
    ...getAevaraSectionLevelStyle("subsection"),
    textTransform: "uppercase",
    marginBottom: 4,
  },
  bannerText: { color: "#666", fontSize: 12, lineHeight: 18 },
  bodyBlock: {
    marginBottom: 14,
  },
  bodyTitle: {
    ...getAevaraSectionLevelStyle("planet"),
    marginBottom: 8,
    textTransform: "capitalize",
  },
  frameBlock: {
    marginBottom: 14,
  },
  frameTitle: {
    ...getAevaraSectionLevelStyle("section"),
    marginBottom: 8,
    textTransform: "uppercase",
  },
  sectionBlock: {
    marginTop: 10,
    marginBottom: 6,
  },
  nestedBlock: {
    marginTop: 8,
    marginLeft: 4,
    marginBottom: 4,
  },
  sectionHeader: {
    ...getAevaraSectionLevelStyle("section"),
    marginBottom: 6,
    marginTop: 2,
  },
  subSectionHeader: {
    ...getAevaraSectionLevelStyle("subsection"),
    marginBottom: 4,
    marginTop: 2,
  },
  deepSectionHeader: {
    ...getAevaraDeepSectionStyle(),
    marginBottom: 2,
  },
  aspectBlock: {
    marginBottom: 10,
    paddingBottom: 4,
  },
  aspectTitle: {
    ...getAevaraSectionLevelStyle("subsection"),
    marginBottom: 6,
    fontFamily: "monospace",
  },
  aspectSection: {
    marginBottom: 10,
  },
});
