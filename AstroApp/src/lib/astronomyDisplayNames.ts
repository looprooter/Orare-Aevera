/** Astronomy platform display aliases — presentation only; source field IDs unchanged. */

type DisplayContext = {
  sectionKey?: string;
  groupKey?: string;
  frameKey?: string;
};

const FIELD_DISPLAY_NAMES: Record<string, string> = {
  distance_au: "Distance",
  distance_km: "Distance",
  distance_million_km: "Distance",
  velocity_km_per_s: "Speed",
  velocity_km_per_day: "Speed",
  speed_au_per_day: "Speed",
  distance_rate_km_per_day: "Distance rate",
  distance_rate_km_per_s: "Distance rate",
  phase_angle_deg: "Phase angle",
  illumination_fraction: "Illumination",
  illumination_percent: "Illumination",
  elongation_deg: "Solar Elongation",
  ecliptic_longitude_deg: "λ (Ecliptic Longitude)",
  ecliptic_latitude_deg: "β (Ecliptic Latitude)",
  ra_deg: "α (Right Ascension)",
  dec_deg: "δ (Declination)",
  retrograde: "Retrograde",
  direct_motion: "Direct motion",
  station_candidate: "Station",
  perigee_candidate: "Perigee",
  apogee_candidate: "Apogee",
  moon_age_days_approx: "Moon age",
  julian_date: "Julian Date",
  tt_seconds_since_j2000: "TT Since J2000",
  ast_mayan_atomic_s: "Mayan Atomic Time",
  utc_iso: "UTC",
  approaching_sun: "Approaching Sun",
  receding_from_sun: "Receding from Sun",
  perihelion_candidate: "Perihelion",
  aphelion_candidate: "Aphelion",
  approaching_earth: "Approaching Earth",
  receding_from_earth: "Receding from Earth",
  obliquity_mean_deg: "Mean Obliquity ε₀",
  obliquity_true_deg: "True Obliquity ε",
  nutation_longitude_deg: "Nutation in Longitude Δψ",
  nutation_obliquity_deg: "Nutation in Obliquity Δε",
  ascending_node_deg: "Ascending Node ☊",
  descending_node_deg: "Descending Node ☋",
  since_j2000_deg: "Precession since J2000",
  since_mayan_epoch_deg: "Precession since Mayan Epoch",
  since_mayan_epoch_rad: "Precession since Mayan Epoch",
  zeta_arcsec: "IAU Precession Angle ζ",
  z_arcsec: "IAU Precession Angle z",
  theta_arcsec: "IAU Precession Angle θ",
  reference_origin: "Reference Origin",
  reference_star: "Reference Star",
  reference_epoch_label: "Reference Epoch",
  current_ayanamsha_deg: "Current Ayanamsha",
};

const GROUP_DISPLAY_NAMES: Record<string, string> = {
  distance: "Distance",
  position: "Position",
  velocity: "Velocity",
  coordinates: "Coordinates",
  apparent_coordinates: "Apparent Coordinates",
  ecliptic: "Ecliptic",
  equatorial: "Equatorial",
  distance_rates: "Distance Rates",
  ecliptic_rates: "Ecliptic Rates",
  apparent_motion: "Apparent Motion",
  lunar_orbital_motion: "Lunar Orbital Motion",
  motion_state: "Motion State",
  orbital_state: "Orbital State",
  orbital_nodes: "Orbital Nodes",
  obliquity: "Obliquity",
  nutation: "Nutation",
  precession: "Precession",
  iau_precession_angles: "IAU Precession Angles",
  sidereal_reference_frames: "Sidereal Reference Frames",
  fagan_bradley: "Fagan–Bradley",
  lahiri: "Lahiri",
  raman: "Raman",
  krishnamurti: "Krishnamurti",
  yukteswar: "Yukteswar",
  phase_illumination: "Phase & Illumination",
  geocentric_frame: "Geocentric Frame",
  heliocentric_frame: "Heliocentric Frame",
  au: "AU components",
  km: "Kilometer components",
  components_au_per_day: "Velocity (AU/day)",
  components_km_per_s: "Velocity (km/s)",
  components_km_per_day: "Velocity (km/day)",
  bodies: "Bodies",
  relationships: "Planetary relationships",
  exact_now: "Exact aspects now",
};

const SECTION_GROUP_NAMES: Record<string, Record<string, string>> = {
  heliocentric: {
    ecliptic_rates: "Ecliptic Rates (λ̇ / β̇)",
    orbital_state: "Orbital State",
  },
  geocentric: {
    apparent_coordinates: "Apparent Coordinates",
    apparent_motion: "Apparent Motion (Geocentric Frame)",
    motion_state: "Motion State",
  },
  earth_orientation: {
    obliquity: "Obliquity",
    nutation: "Nutation",
    precession: "Precession",
    iau_precession_angles: "IAU Precession Angles",
    sidereal_reference_frames: "Sidereal Reference Frames",
  },
  lunar: {
    lunar_orbital_motion: "Lunar Orbital Motion",
    motion_state: "Motion State",
    orbital_state: "Orbital State",
    phase_illumination: "Phase & Illumination",
    orbital_nodes: "Orbital Nodes",
  },
};

const NESTED_REGISTRY_FIELD_MAP: Record<string, Record<string, string>> = {
  distance_rates: {
    km_per_day: "distance_rate_km_per_day",
    km_per_s: "distance_rate_km_per_s",
  },
  ecliptic_rates: {
    longitude_deg_per_day: "longitude_rate_deg_per_day",
    longitude_arcsec_per_hour: "longitude_rate_arcsec_per_hour",
    latitude_deg_per_day: "latitude_rate_deg_per_day",
    latitude_arcsec_per_hour: "latitude_rate_arcsec_per_hour",
  },
  apparent_motion: {
    longitude_deg_per_day: "longitude_rate_deg_per_day",
    longitude_arcsec_per_hour: "longitude_rate_arcsec_per_hour",
    latitude_deg_per_day: "latitude_rate_deg_per_day",
    latitude_arcsec_per_hour: "latitude_rate_arcsec_per_hour",
  },
  lunar_orbital_motion: {
    longitude_deg_per_day: "longitude_rate_deg_per_day",
    longitude_arcsec_per_hour: "longitude_rate_arcsec_per_hour",
    latitude_deg_per_day: "latitude_rate_deg_per_day",
    latitude_arcsec_per_hour: "latitude_rate_arcsec_per_hour",
  },
  ecliptic: {
    ecliptic_longitude_deg: "ecliptic_longitude_deg",
    ecliptic_latitude_deg: "ecliptic_latitude_deg",
  },
  equatorial: {
    ra_deg: "ra_deg",
    dec_deg: "dec_deg",
  },
  obliquity: {
    obliquity_mean_deg: "obliquity_mean_deg",
    obliquity_true_deg: "obliquity_true_deg",
  },
  nutation: {
    nutation_longitude_deg: "nutation_longitude_deg",
    nutation_obliquity_deg: "nutation_obliquity_deg",
  },
  precession: {
    since_j2000_deg: "precession_since_j2000_deg",
    since_mayan_epoch_deg: "precession_since_mayan_epoch_deg",
    since_mayan_epoch_rad: "precession_since_mayan_epoch_rad",
  },
  iau_precession_angles: {
    zeta_arcsec: "precession_angle_zeta_arcsec",
    z_arcsec: "precession_angle_z_arcsec",
    theta_arcsec: "precession_angle_theta_arcsec",
  },
  orbital_nodes: {
    ascending_node_deg: "ascending_node_deg",
    descending_node_deg: "descending_node_deg",
  },
  fagan_bradley: {
    current_ayanamsha_deg: "ayanamsha_fagan_bradley_deg",
  },
  lahiri: {
    current_ayanamsha_deg: "ayanamsha_lahiri_deg",
  },
  raman: {
    current_ayanamsha_deg: "ayanamsha_raman_deg",
  },
  krishnamurti: {
    current_ayanamsha_deg: "ayanamsha_krishnamurti_deg",
  },
  yukteswar: {
    current_ayanamsha_deg: "ayanamsha_yukteswar_deg",
  },
};

const NESTED_FIELD_LABELS: Record<string, Record<string, string>> = {
  ecliptic_rates: {
    longitude_deg_per_day: "Ecliptic Longitude Rate (λ̇)",
    longitude_arcsec_per_hour: "Ecliptic Longitude Rate (λ̇)",
    latitude_deg_per_day: "Ecliptic Latitude Rate (β̇)",
    latitude_arcsec_per_hour: "Ecliptic Latitude Rate (β̇)",
  },
  apparent_motion: {
    longitude_deg_per_day: "Apparent Geocentric Longitude Rate (λ̇)",
    longitude_arcsec_per_hour: "Apparent Geocentric Longitude Rate (λ̇)",
    latitude_deg_per_day: "Apparent Geocentric Latitude Rate (β̇)",
    latitude_arcsec_per_hour: "Apparent Geocentric Latitude Rate (β̇)",
  },
  lunar_orbital_motion: {
    longitude_deg_per_day: "Lunar Longitude Rate (λ̇)",
    longitude_arcsec_per_hour: "Lunar Longitude Rate (λ̇)",
    latitude_deg_per_day: "Lunar Latitude Rate (β̇)",
    latitude_arcsec_per_hour: "Lunar Latitude Rate (β̇)",
  },
};

const NESTED_FIELD_UNITS: Record<string, Record<string, string>> = {
  ecliptic_rates: {
    longitude_deg_per_day: "°/d",
    longitude_arcsec_per_hour: "″/h",
    latitude_deg_per_day: "°/d",
    latitude_arcsec_per_hour: "″/h",
  },
  apparent_motion: {
    longitude_deg_per_day: "°/d",
    longitude_arcsec_per_hour: "″/h",
    latitude_deg_per_day: "°/d",
    latitude_arcsec_per_hour: "″/h",
  },
  lunar_orbital_motion: {
    longitude_deg_per_day: "°/d",
    longitude_arcsec_per_hour: "″/h",
    latitude_deg_per_day: "°/d",
    latitude_arcsec_per_hour: "″/h",
  },
};

export function getAstronomyGroupDisplayName(
  groupKey: string,
  sectionKey?: string,
): string {
  if (sectionKey && SECTION_GROUP_NAMES[sectionKey]?.[groupKey]) {
    return SECTION_GROUP_NAMES[sectionKey][groupKey];
  }
  return GROUP_DISPLAY_NAMES[groupKey] ?? groupKey.replace(/_/g, " ");
}

export function getAstronomyDisplayName(
  fieldId: string,
  context?: DisplayContext,
): string {
  if (context?.groupKey && NESTED_FIELD_LABELS[context.groupKey]?.[fieldId]) {
    return NESTED_FIELD_LABELS[context.groupKey][fieldId];
  }
  return FIELD_DISPLAY_NAMES[fieldId] ?? fieldId.replace(/_/g, " ");
}

export function getAstronomyNestedUnit(
  groupKey: string | undefined,
  fieldKey: string,
): string | null {
  if (!groupKey) return null;
  return NESTED_FIELD_UNITS[groupKey]?.[fieldKey] ?? null;
}

export function resolveAstronomyRegistryFieldId(
  groupKey: string | undefined,
  fieldKey: string,
): string {
  if (groupKey && NESTED_REGISTRY_FIELD_MAP[groupKey]?.[fieldKey]) {
    return NESTED_REGISTRY_FIELD_MAP[groupKey][fieldKey];
  }
  if (FIELD_DISPLAY_NAMES[fieldKey]) {
    return fieldKey;
  }
  return fieldKey;
}

export function resolveAspectRegistryFieldId(
  fieldKey: string,
  value: unknown,
): string {
  if (fieldKey === "type" && typeof value === "string") {
    return `aspect_${value}`;
  }
  if (fieldKey === "closeness" && typeof value === "string") {
    return `closeness_${value}`;
  }
  if (fieldKey === "separation") {
    return "separation_deg";
  }
  return fieldKey;
}

export function getAspectDisplayName(key: string): string {
  const aspectLabels: Record<string, string> = {
    type: "Aspect",
    separation: "Separation",
    closeness: "Closeness",
    exact: "Exact Alignment",
    applying: "Applying",
    separating: "Separating",
    body_a: "Body A",
    body_b: "Body B",
    orb_deg: "Orb",
  };
  return aspectLabels[key] ?? getAstronomyDisplayName(key);
}
