export type ObservatoryPlatforms = {
  developer: Record<string, unknown>;
  astronomy: {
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
  astrology: {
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
};

export type CosmologyLiveViewModel = {
  layer: "view_model";
  meta: {
    pipeline: string;
    engine: string;
    t: number;
    julian_date: number;
    tt_seconds_since_j2000: number;
  };
  observatory: ObservatoryPlatforms;
  time: {
    scales: {
      utc_iso: string;
      tai_iso: string;
      tt_iso: string;
      tdb_iso: string;
      t_atomic: number;
      jd_utc: number;
      offsets: {
        tai_minus_utc_seconds: number;
        tt_minus_tai_seconds: number;
        tdb_minus_tt_seconds: number;
      };
    };
    jd_audit: {
      epoch_jd: number;
      current_jd: number;
      elapsed_days: number;
      elapsed_seconds: number;
      delta_seconds: number;
    };
    longitude_frames: {
      ayanamsha_deg: number;
      sun: { tropical_deg: number; sidereal_deg: number };
      moon: { tropical_deg: number; sidereal_deg: number };
    };
  };
  sun: BodyView;
  moon: BodyView & {
    lunar_phase_deg: number;
    nodes: { ascending_deg: number; descending_deg: number };
    derived: LunarDerived;
  };
  earth: BodyView;
  planets: Record<string, BodyView>;
  orientation: Record<string, number | string | Record<string, number>>;
  lunar: LunarDerived & {
    phase_deg: number;
    nodes: { ascending_deg: number; descending_deg: number };
  };
  motion: {
    retrograde_planets: string[];
    planets: Record<
      string,
      {
        heliocentric_longitude_rate_deg_per_day: number;
        retrograde: boolean;
        direct_motion: boolean;
      }
    >;
  };
  aspects: {
    exact_now: Array<{
      body_a: string;
      body_b: string;
      aspect: string;
      orb_deg: number;
    }>;
  };
  screening: {
    eclipse_screening: {
      solar_eclipse_candidate: boolean;
      lunar_eclipse_candidate: boolean;
    };
  };
};

type BodyView = {
  name: string;
  ecliptic: { longitude_deg: number; latitude_deg: number };
  equatorial: { ra_deg: number; dec_deg: number };
  distance_au: number;
  speed_au_per_day: number | null;
  motion?: {
    retrograde?: boolean;
    heliocentric_longitude_rate_deg_per_day?: number;
  };
  geocentric?: {
    ecliptic_longitude_deg: number;
    distance_au: number;
  };
};

type LunarDerived = {
  illumination_percent: number;
  phase_fraction: number;
  waxing: boolean;
  waning: boolean;
  moon_age_days_approx: number | null;
};

export type CosmologyLiveResponse = {
  pipeline: string;
  architecture: { no_crossover: boolean };
  view_model: CosmologyLiveViewModel;
};
