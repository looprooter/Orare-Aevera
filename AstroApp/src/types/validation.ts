export type ExternalBodyReference = {
  ecliptic_longitude_deg: number;
  ecliptic_latitude_deg: number;
  distance_au: number;
};

export type ValidationSnapshotResponse = {
  snapshot: {
    id: string;
    label: string;
    utc_iso: string;
    description: string;
    mayan_epoch_unchanged: boolean;
  };
  external_reference: {
    id: string;
    label: string;
    utc_iso: string;
    description: string;
    sources: Array<{
      name: string;
      ephemeris?: string;
      url?: string;
      notes?: string;
    }>;
    phase_constraint: {
      moon_sun_separation_deg: number;
      tolerance_deg: number;
      external_separation_deg: number;
      phase_name: string;
      external_constraint_met: boolean;
    };
    sun: ExternalBodyReference;
    moon: ExternalBodyReference;
  };
  t_atomic: number;
  time_consistency: {
    tt_minus_tai_expected_s: number;
    tt_minus_tai_actual_s: number;
    tt_minus_tai_ok: boolean;
    tdb_minus_tt_ms: number;
    tdb_minus_tt_ok: boolean;
    jd_delta_seconds: number;
    jd_consistency_ok: boolean;
  };
  sun: {
    external: ExternalBodyReference;
    internal: ExternalBodyReference & { ra_deg: number; dec_deg: number };
    crosscheck: CrosscheckRow;
  };
  moon: {
    external: ExternalBodyReference;
    internal: ExternalBodyReference & {
      ra_deg: number;
      dec_deg: number;
      pipeline: Record<string, number | string | null>;
    };
    crosscheck: CrosscheckRow;
  };
  phase: {
    external: {
      sun_longitude_deg: number;
      moon_longitude_deg: number;
      separation_deg: number;
      phase_name: string;
      constraint_deg: number;
    };
    internal: {
      sun_longitude_deg: number;
      moon_longitude_deg: number;
      separation_deg: number;
      phase_name: string;
    };
    audit: {
      external_reference_separation_deg: number;
      external_constraint_deg: number;
      external_error_from_180_deg: number;
      internal_computed_separation_deg: number;
      internal_error_from_180_deg: number;
      internal_within_tolerance: boolean;
      external_within_tolerance: boolean;
      phase_name_external: string;
    };
  };
  planets: Array<{
    name: string;
    tropical_longitude_deg: number;
    sidereal_longitude_deg: number;
    ra_deg: number;
    dec_deg: number;
    distance_au: number;
    frame?: string;
    external_reference?: string;
  }>;
  crosscheck?: CrosscheckRow[];
  diagnosis_hints: string[];
  internal: import("./cosmic").CosmicStateResponse;
};

type CrosscheckRow = {
  body: string;
  source: string;
  reference_longitude_deg: number;
  reference_distance_au: number;
  computed_longitude_deg: number;
  computed_distance_au: number;
  error_longitude_deg: number;
  error_distance_au: number;
};
