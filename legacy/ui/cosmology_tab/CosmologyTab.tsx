/**
 * ARCHIVED — Phase 18B (legacy/ui/cosmology_tab/)
 * Former AstroApp Cosmology tab. Superseded by Observatory.
 * Requires AstroApp @/ path aliases to compile.
 */
import { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { fetchCosmologyLive, fetchValidationSnapshot, getApiBaseUrl } from "@/lib/cosmicApi";
import { moonPhaseName, zodiacLabel } from "@/lib/labels";
import type { CosmologyLiveViewModel } from "@/types/cosmologyLive";
import type { ValidationSnapshotResponse } from "@/types/validation";

function fmt(n: number, digits = 4): string {
  return Number.isFinite(n) ? n.toFixed(digits) : "—";
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.row}>
      <Text style={styles.label}>{label}</Text>
      <Text style={styles.value}>{value}</Text>
    </View>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <View style={styles.section}>
      <Text style={styles.sectionTitle}>{title}</Text>
      {children}
    </View>
  );
}

function BodyBlock({ title, body }: { title: string; body: CosmologyLiveViewModel["sun"] }) {
  return (
    <Section title={title}>
      <Row label="Ecliptic λ" value={zodiacLabel(body.ecliptic.longitude_deg)} />
      <Row label="Ecliptic β" value={`${fmt(body.ecliptic.latitude_deg)}°`} />
      <Row label="Distance" value={`${fmt(body.distance_au, 6)} AU`} />
      <Row label="RA" value={`${fmt(body.equatorial.ra_deg)}°`} />
      <Row label="Dec" value={`${fmt(body.equatorial.dec_deg)}°`} />
      {body.speed_au_per_day != null ? (
        <Row label="Speed" value={`${fmt(body.speed_au_per_day, 6)} AU/d`} />
      ) : null}
      {body.motion?.retrograde != null ? (
        <Row label="Motion" value={body.motion.retrograde ? "Retrograde" : "Direct"} />
      ) : null}
      {body.geocentric ? (
        <Row
          label="Geocentric λ"
          value={zodiacLabel(body.geocentric.ecliptic_longitude_deg)}
        />
      ) : null}
    </Section>
  );
}

export default function CosmologyTab() {
  const [live, setLive] = useState<CosmologyLiveViewModel | null>(null);
  const [validation, setValidation] = useState<ValidationSnapshotResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (isRefresh = false) => {
    if (!isRefresh) setLoading(true);
    if (!isRefresh) setError(null);
    try {
      const [data, snap] = await Promise.all([
        fetchCosmologyLive(),
        fetchValidationSnapshot("blue_moon_2026"),
      ]);
      setLive(data.view_model);
      setValidation(snap);
      setError(null);
    } catch (e) {
      if (!isRefresh) {
        setLive(null);
        setValidation(null);
      }
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load(false);
    const id = setInterval(() => load(true), 5000);
    return () => clearInterval(id);
  }, [load]);

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <Text style={styles.title}>Cosmology_v1</Text>
        <Text style={styles.subtitle}>Live simulation · VSOP87 · Mayan Epoch</Text>
        <Text style={styles.api}>API: {getApiBaseUrl()}</Text>

        {loading && !live && !error ? (
          <View style={styles.loadingBox}>
            <ActivityIndicator color="#8af" style={styles.spinner} />
            <Text style={styles.loadingText}>
              Connecting to Cosmic API…{"\n"}
              (calculation is under 1 ms — if this hangs, it is a network issue)
            </Text>
          </View>
        ) : null}

        {error ? (
          <View style={styles.errorBox}>
            <Text style={styles.errorTitle}>Cannot reach Cosmic API</Text>
            <Text style={styles.errorText}>{error}</Text>
            <Text style={styles.hint}>
              1. Repo root: poetry run python -m api.server{"\n"}
              2. AstroApp/.env → EXPO_PUBLIC_COSMIC_API_URL=http://WiFi-IP:8000{"\n"}
              3. Restart Expo: npx expo start -c{"\n"}
              4. Same Wi‑Fi, VPN off. iOS may need HTTPS tunnel if still blocked.
            </Text>
            <Pressable style={styles.button} onPress={() => load(false)}>
              <Text style={styles.buttonText}>Retry</Text>
            </Pressable>
          </View>
        ) : null}

        {validation ? (
          <>
            <Section title="Validation snapshot — Blue Moon 2026">
              <Text style={styles.helpText}>{validation.snapshot.description}</Text>
              <Row label="Snapshot UTC" value={validation.snapshot.utc_iso} />
              <Row label="Mayan Epoch unchanged" value="yes" />
              <Row
                label="External source"
                value={validation.external_reference.sources[0]?.name ?? "—"}
              />
              <Row
                label="Ephemeris"
                value={validation.external_reference.sources[0]?.ephemeris ?? "—"}
              />
            </Section>

            <Section title="Snapshot §1 — Time (Cosmology_v1 internal)">
              <Row label="UTC" value={validation.internal.time.utc_iso} />
              <Row label="TAI" value={validation.internal.time.tai_iso} />
              <Row label="TT" value={validation.internal.time.tt_iso} />
              <Row label="TDB" value={validation.internal.time.tdb_iso} />
              <Row label="Mayan Atomic (s)" value={fmt(validation.t_atomic, 3)} />
              <Row label="JD" value={fmt(validation.internal.time.jd_utc, 9)} />
              <Row
                label="TT − TAI"
                value={`${fmt(validation.time_consistency.tt_minus_tai_actual_s, 3)} s ${validation.time_consistency.tt_minus_tai_ok ? "OK" : "FAIL"}`}
              />
              <Row
                label="TDB − TT"
                value={`${fmt(validation.time_consistency.tdb_minus_tt_ms, 3)} ms ${validation.time_consistency.tdb_minus_tt_ok ? "OK" : "FAIL"}`}
              />
              <Row
                label="JD delta (s)"
                value={`${fmt(validation.time_consistency.jd_delta_seconds, 9)} ${validation.time_consistency.jd_consistency_ok ? "OK" : "FAIL"}`}
              />
            </Section>

            <Section title="Snapshot §2 — Sun (JPL vs Cosmology_v1)">
              <Row
                label="JPL λ"
                value={zodiacLabel(validation.sun.external.ecliptic_longitude_deg)}
              />
              <Row
                label="Cosmology_v1 λ"
                value={zodiacLabel(validation.sun.internal.ecliptic_longitude_deg)}
              />
              <Row
                label="Δλ"
                value={`${fmt(validation.sun.crosscheck.error_longitude_deg, 4)}°`}
              />
              <Row
                label="JPL distance"
                value={`${fmt(validation.sun.external.distance_au, 6)} AU`}
              />
              <Row
                label="Cosmology_v1 distance"
                value={`${fmt(validation.sun.internal.distance_au, 6)} AU`}
              />
            </Section>

            <Section title="Snapshot §3 — Moon (JPL vs Cosmology_v1)">
              <Row
                label="JPL λ"
                value={zodiacLabel(validation.moon.external.ecliptic_longitude_deg)}
              />
              <Row
                label="Cosmology_v1 λ"
                value={zodiacLabel(validation.moon.internal.ecliptic_longitude_deg)}
              />
              <Row
                label="Δλ"
                value={`${fmt(validation.moon.crosscheck.error_longitude_deg, 4)}°`}
              />
              <Row
                label="JPL distance"
                value={`${fmt(validation.moon.external.distance_au, 6)} AU`}
              />
              <Row
                label="Cosmology_v1 distance"
                value={`${fmt(validation.moon.internal.distance_au, 6)} AU`}
              />
              <Text style={styles.helpText}>Cosmology_v1 lunar pipeline (diagnostics only)</Text>
              <Row label="Mean Longitude" value={fmt(Number(validation.moon.internal.pipeline.mean_longitude_deg), 4)} />
              <Row label="Mean Anomaly" value={fmt(Number(validation.moon.internal.pipeline.moon_mean_anomaly_deg), 4)} />
              <Row label="Mean Elongation" value={fmt(Number(validation.moon.internal.pipeline.mean_elongation_deg), 4)} />
              <Row label="Periodic Correction" value={fmt(Number(validation.moon.internal.pipeline.periodic_correction_deg), 4)} />
              <Row label="Latitude" value={`${fmt(Number(validation.moon.internal.pipeline.latitude_deg), 4)}°`} />
              <Row label="Ascending Node" value={zodiacLabel(Number(validation.moon.internal.pipeline.ascending_node_deg))} />
              <Row label="Arg. Perigee" value={fmt(Number(validation.moon.internal.pipeline.argument_of_perigee_deg), 4)} />
              <Row label="Eccentric Anomaly" value={validation.moon.internal.pipeline.eccentric_anomaly_deg == null ? "N/A (Meeus series)" : String(validation.moon.internal.pipeline.eccentric_anomaly_deg)} />
            </Section>

            <Section title="Snapshot §4 — Full Moon phase (180° constraint)">
              <Text style={styles.helpText}>
                External reference defines Full Moon as Moon − Sun = 180° (JPL Horizons DE441).
              </Text>
              <Row
                label="JPL Sun λ"
                value={zodiacLabel(validation.phase.external.sun_longitude_deg)}
              />
              <Row
                label="JPL Moon λ"
                value={zodiacLabel(validation.phase.external.moon_longitude_deg)}
              />
              <Row
                label="JPL Moon − Sun"
                value={`${fmt(validation.phase.external.separation_deg, 4)}° (${validation.phase.external.phase_name})`}
              />
              <Row
                label="JPL error from 180°"
                value={`${fmt(validation.phase.audit.external_error_from_180_deg, 4)}° ${validation.phase.audit.external_within_tolerance ? "OK" : "FAIL"}`}
              />
              <Row
                label="Cosmology_v1 Moon − Sun"
                value={`${fmt(validation.phase.internal.separation_deg, 4)}° (${validation.phase.internal.phase_name})`}
              />
              <Row
                label="Cosmology_v1 error from 180°"
                value={`${fmt(validation.phase.audit.internal_error_from_180_deg, 4)}° ${validation.phase.audit.internal_within_tolerance ? "OK" : "OUT OF TOL"}`}
              />
              {!validation.phase.audit.internal_within_tolerance ? (
                <Text style={styles.warnText}>
                  Cosmology_v1 phase does not match external Full Moon constraint — trace lunar model, do not recalibrate epoch.
                </Text>
              ) : null}
            </Section>

            <Section title="Snapshot §5 — Planets (Cosmology_v1 only)">
              {validation.planets.map((p) => (
                <Row
                  key={p.name}
                  label={p.name}
                  value={`${zodiacLabel(p.tropical_longitude_deg)} · ${fmt(p.distance_au, 4)} AU`}
                />
              ))}
            </Section>

            <Section title="Diagnosis hints">
              {validation.diagnosis_hints.map((hint, i) => (
                <Text key={i} style={styles.helpText}>
                  • {hint}
                </Text>
              ))}
            </Section>
          </>
        ) : null}

        {live ? (
          <>
            <Section title="Live pipeline (Phase 17B)">
              <Row label="Engine" value={live.meta.engine} />
              <Row label="Pipeline" value={live.meta.pipeline} />
              <Row label="Mayan t (s)" value={fmt(live.meta.t, 3)} />
            </Section>

            <Section title="Time diagnostics">
              <Row label="UTC" value={live.time.scales.utc_iso} />
              <Row label="TAI" value={live.time.scales.tai_iso} />
              <Row label="TT" value={live.time.scales.tt_iso} />
              <Row label="TDB" value={live.time.scales.tdb_iso} />
              <Row label="Mayan Atomic Time (s)" value={fmt(live.time.scales.t_atomic, 3)} />
              <Row label="Julian Date (UTC)" value={fmt(live.time.scales.jd_utc, 9)} />
              <Row
                label="TAI - UTC"
                value={`${fmt(live.time.scales.offsets.tai_minus_utc_seconds, 3)} s`}
              />
              <Row
                label="TT - TAI"
                value={`${fmt(live.time.scales.offsets.tt_minus_tai_seconds, 3)} s`}
              />
              <Row
                label="TDB - TT"
                value={`${fmt(live.time.scales.offsets.tdb_minus_tt_seconds * 1000.0, 3)} ms`}
              />
            </Section>

            <Section title="Derived lunar">
              <Row
                label="Illumination"
                value={`${fmt(live.lunar.illumination_percent, 2)}%`}
              />
              <Row label="Phase fraction" value={fmt(live.lunar.phase_fraction, 4)} />
              <Row
                label="Waxing / Waning"
                value={
                  live.lunar.waxing ? "Waxing" : live.lunar.waning ? "Waning" : "—"
                }
              />
              <Row label="Phase Name" value={moonPhaseName(live.lunar.phase_deg)} />
              {live.lunar.moon_age_days_approx != null ? (
                <Row
                  label="Moon age (approx)"
                  value={`${fmt(live.lunar.moon_age_days_approx, 2)} d`}
                />
              ) : null}
            </Section>

            <BodyBlock title="Sun" body={live.sun} />
            <BodyBlock title="Moon" body={live.moon} />
            <BodyBlock title="Earth (heliocentric)" body={live.earth} />

            <Section title="Motion">
              <Row
                label="Retrograde planets"
                value={
                  live.motion.retrograde_planets.length
                    ? live.motion.retrograde_planets.join(", ")
                    : "none"
                }
              />
            </Section>

            {live.aspects.exact_now.length ? (
              <Section title="Exact aspects (now)">
                {live.aspects.exact_now.map((a, i) => (
                  <Row
                    key={i}
                    label={`${a.body_a}–${a.body_b}`}
                    value={`${a.aspect} (orb ${fmt(a.orb_deg, 2)}°)`}
                  />
                ))}
              </Section>
            ) : null}

            <Section title="Eclipse screening">
              <Row
                label="Solar candidate"
                value={live.screening.eclipse_screening.solar_eclipse_candidate ? "yes" : "no"}
              />
              <Row
                label="Lunar candidate"
                value={live.screening.eclipse_screening.lunar_eclipse_candidate ? "yes" : "no"}
              />
            </Section>

            <Section title="Tropical / sidereal">
              <Row
                label="Ayanamsha"
                value={`${fmt(live.time.longitude_frames.ayanamsha_deg, 6)}°`}
              />
              <Row
                label="Sun Tropical"
                value={zodiacLabel(live.time.longitude_frames.sun.tropical_deg)}
              />
              <Row
                label="Sun Sidereal"
                value={zodiacLabel(live.time.longitude_frames.sun.sidereal_deg)}
              />
            </Section>

            <Section title="Planets">
              {Object.entries(live.planets).map(([name, p]) => (
                <Row
                  key={name}
                  label={name}
                  value={`${zodiacLabel(p.ecliptic.longitude_deg)} · ${fmt(p.distance_au, 4)} AU${
                    p.motion?.retrograde ? " · R" : ""
                  }`}
                />
              ))}
            </Section>
          </>
        ) : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#000000" },
  scroll: { flex: 1 },
  content: { paddingHorizontal: 20, paddingBottom: 40 },
  title: {
    color: "#ffffff",
    fontSize: 22,
    fontWeight: "700",
    marginTop: 8,
    letterSpacing: 0.5,
  },
  subtitle: { color: "#666", fontSize: 13, marginTop: 4, marginBottom: 4 },
  api: { color: "#6af", fontSize: 12, marginBottom: 16, fontFamily: "monospace" },
  loadingBox: { alignItems: "center", marginVertical: 24 },
  spinner: { marginBottom: 12 },
  loadingText: {
    color: "#888",
    fontSize: 12,
    textAlign: "center",
    lineHeight: 18,
    paddingHorizontal: 12,
  },
  section: { marginBottom: 20 },
  warnText: { color: "#f99", fontSize: 11, marginTop: 8 },
  helpText: { color: "#666", fontSize: 11, marginBottom: 4 },
  sectionTitle: {
    color: "#8af",
    fontSize: 14,
    fontWeight: "600",
    marginBottom: 8,
    textTransform: "uppercase",
    letterSpacing: 1,
  },
  row: {
    flexDirection: "row",
    justifyContent: "space-between",
    paddingVertical: 4,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: "#1a1a1a",
  },
  label: { color: "#888", fontSize: 13, flex: 1 },
  value: {
    color: "#e0e0e0",
    fontSize: 13,
    fontFamily: "monospace",
    textAlign: "right",
    flex: 1,
  },
  errorBox: {
    backgroundColor: "#111",
    borderRadius: 8,
    padding: 16,
    borderWidth: 1,
    borderColor: "#331111",
  },
  errorTitle: { color: "#f66", fontSize: 15, fontWeight: "600", marginBottom: 8 },
  errorText: { color: "#aaa", fontSize: 12, marginBottom: 12, fontFamily: "monospace" },
  hint: { color: "#666", fontSize: 11, lineHeight: 16, marginBottom: 12 },
  button: {
    alignSelf: "flex-start",
    backgroundColor: "#1a2a3a",
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 6,
  },
  buttonText: { color: "#8af", fontSize: 14 },
});
