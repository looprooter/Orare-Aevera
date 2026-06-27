import { AstronomyPlatform } from "@/components/observatory/AstronomyPlatform";
import type { FieldMetadata } from "@/types/fieldMetadata";

type AstrologyPlatformData = {
  platform: string;
  phase?: string;
  mayan_atomic?: Record<string, unknown>;
  heliocentric?: { bodies?: Record<string, Record<string, unknown>> };
  geocentric?: { bodies?: Record<string, Record<string, unknown>> };
  lunar?: {
    geocentric_frame?: Record<string, unknown>;
    heliocentric_frame?: Record<string, unknown>;
  };
  aspects?: {
    relationships?: Array<Record<string, unknown>>;
    exact_now?: Array<Record<string, unknown>>;
  };
  earth_orientation?: Record<string, unknown>;
  section_defaults?: Record<string, boolean>;
};

type Props = {
  platform: AstrologyPlatformData;
  fieldMetadata?: Record<string, FieldMetadata>;
};

export function AstrologyPlatform({ platform, fieldMetadata }: Props) {
  return (
    <AstronomyPlatform
      platform={platform}
      fieldMetadata={fieldMetadata}
      bannerTitle="Astrology"
      bannerText="Astrology Interface — a slightly more light weight astronomy display"
    />
  );
}
