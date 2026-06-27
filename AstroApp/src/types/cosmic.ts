export type BodyState = {
  name: string;
  ecliptic_longitude_deg: number;
  ecliptic_latitude_deg: number;
  distance_au: number;
  ra_deg: number;
  dec_deg: number;
};

export type CosmicStateResponse = {
  t: number;
  julian_date: number;
  time: {
    t_atomic: number;
    t_utc: number;
    t_tai: number;
    t_tt: number;
    t_tdb: number;
    jd: number;
    jd_utc: number;
    jd_epoch: number;
    jd_tt: number;
    jd_tdb: number;
    utc_iso: string;
    tai_iso: string;
    tt_iso: string;
    tdb_iso: string;
    offsets: {
      tai_minus_utc_seconds: number;
      tt_minus_tai_seconds: number;
      tdb_minus_tt_seconds: number;
    };
  };
  sun: BodyState;
  moon: BodyState;
  earth: BodyState;
  lunar_phase_deg: number;
  phase_audit: {
    sun_longitude_deg: number;
    moon_longitude_deg: number;
    phase_angle_deg: number;
  };
  lunar_nodes: { ascending_deg: number; descending_deg: number };
  longitude_frames: {
    ayanamsha_deg: number;
    sun: { tropical_deg: number; sidereal_deg: number };
    moon: { tropical_deg: number; sidereal_deg: number };
  };
  orientation: {
    precession_rad: number;
    precession_since_j2000_deg: number;
    precession_since_mayan_epoch_rad: number;
    nutation_longitude_deg: number;
    nutation_obliquity_deg: number;
    obliquity_mean_deg: number;
    obliquity_true_deg: number;
  };
  jd_audit: {
    epoch_jd: number;
    current_jd: number;
    elapsed_days: number;
    elapsed_seconds: number;
    elapsed_seconds_from_days: number;
    delta_seconds: number;
  };
  planets: Record<string, BodyState>;
};
