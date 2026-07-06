//! Phase 10.6 / 10.9D — calendar artifact execution (calendar_v1-1-1); live t at op boundary.

use crate::engine_time;
use serde_json::{json, Map, Value};
use std::sync::OnceLock;

const PACK_JSON: &str = include_str!("../calendar/artifact_pack.json");

struct CalendarPack {
    zodiac_window_count: usize,
    registry: Value,
    temporal_index: Value,
    month_panels: Vec<Value>,
}

static PACK: OnceLock<CalendarPack> = OnceLock::new();

fn pack() -> &'static CalendarPack {
    PACK.get_or_init(|| {
        let root: Value =
            serde_json::from_str(PACK_JSON).expect("invalid embedded calendar artifact pack");
        let obj = root.as_object().expect("artifact pack must be object");
        let panels = obj
            .get("month_panels")
            .and_then(Value::as_array)
            .cloned()
            .expect("month_panels array required");
        let count = obj
            .get("zodiac_window_count")
            .and_then(Value::as_u64)
            .unwrap_or(panels.len() as u64) as usize;
        CalendarPack {
            zodiac_window_count: count,
            registry: obj.get("registry").cloned().expect("registry required"),
            temporal_index: obj
                .get("temporal_index")
                .cloned()
                .expect("temporal_index required"),
            month_panels: panels,
        }
    })
}

fn param_i64(params: &Map<String, Value>, key: &str) -> Option<i64> {
    params.get(key).and_then(|v| {
        v.as_i64()
            .or_else(|| v.as_f64().map(|f| f as i64))
            .or_else(|| v.as_u64().map(|u| u as i64))
    })
}

fn param_f64(params: &Map<String, Value>, key: &str) -> Option<f64> {
    params.get(key).and_then(|v| v.as_f64().or_else(|| v.as_i64().map(|i| i as f64)))
}

fn panel_at(index: i64) -> Result<Value, String> {
    let pack = pack();
    if index < 0 || index as usize >= pack.month_panels.len() {
        return Err(format!("month panel not in artifact: {index}"));
    }
    Ok(pack.month_panels[index as usize].clone())
}

fn panel_mid(panel: &Value) -> Option<f64> {
    let window = panel.get("window")?;
    let start = window.get("start_mayan_atomic_s")?.as_f64()?;
    let end = window.get("end_mayan_atomic_s")?.as_f64()?;
    Some((start + end) * 0.5)
}

fn range_row_at<'a>(
    ranges: &'a [Value],
    mayan_atomic_s: f64,
    start_key: &str,
    end_key: &str,
) -> Option<&'a Value> {
    for row in ranges {
        let start = row.get(start_key)?.as_f64()?;
        let end = row.get(end_key)?.as_f64()?;
        if start <= mayan_atomic_s && mayan_atomic_s < end {
            return Some(row);
        }
    }
    None
}

fn zodiac_row_at(mayan_atomic_s: f64) -> Option<Value> {
    let map = pack()
        .temporal_index
        .get("zodiac_window_map")?
        .as_array()?;
    for row in map {
        let start = row.get("start_mayan_atomic_s")?.as_f64()?;
        let end = row.get("end_mayan_atomic_s")?.as_f64()?;
        if start <= mayan_atomic_s && mayan_atomic_s < end {
            return Some(row.clone());
        }
    }
    None
}

fn label_at_events(events: &[Value], mayan_atomic_s: f64) -> Option<String> {
    let mut best: Option<(f64, String)> = None;
    for event in events {
        let t = event.get("mayan_atomic_s")?.as_f64()?;
        if t > mayan_atomic_s {
            continue;
        }
        let label = event
            .get("metadata")?
            .get("label")?
            .as_str()?
            .to_string();
        match best {
            None => best = Some((t, label)),
            Some((bt, _)) if t >= bt => best = Some((t, label)),
            _ => {}
        }
    }
    best.map(|(_, label)| label)
}

fn frozen_graph_lookup(mayan_atomic_s: f64) -> Result<Value, String> {
    let ti = &pack().temporal_index;
    let zw_row = zodiac_row_at(mayan_atomic_s);
    let solar_ranges = ti
        .get("solar_year_ranges")
        .and_then(Value::as_array)
        .map(|v| v.as_slice())
        .unwrap_or(&[]);
    let sy_row = range_row_at(solar_ranges, mayan_atomic_s, "start_mayan_atomic_s", "end_mayan_atomic_s");

    let epoch = ti.get("epoch_segment");
    let in_epoch = epoch
        .and_then(|e| {
            let start = e.get("start_mayan_atomic_s")?.as_f64()?;
            let end = e.get("end_mayan_atomic_s")?.as_f64()?;
            Some(start <= mayan_atomic_s && mayan_atomic_s < end)
        })
        .unwrap_or(false);

    let calendar_solar_year_index = if in_epoch {
        Some(0)
    } else {
        sy_row.and_then(|r| r.get("calendar_solar_year_index").and_then(Value::as_i64))
    };

    let lunar_ranges = ti
        .get("lunar_month_ranges")
        .and_then(Value::as_array)
        .map(|v| v.as_slice())
        .unwrap_or(&[]);
    let lunar_month_row =
        range_row_at(lunar_ranges, mayan_atomic_s, "start_mayan_atomic_s", "end_mayan_atomic_s");

    let graphs = ti.get("event_graphs").and_then(Value::as_object);
    let lunar_events = graphs
        .and_then(|g| g.get("lunar_phase"))
        .and_then(Value::as_array)
        .map(|v| v.as_slice())
        .unwrap_or(&[]);
    let seasonal_events = graphs
        .and_then(|g| g.get("seasonal"))
        .and_then(Value::as_array)
        .map(|v| v.as_slice())
        .unwrap_or(&[]);

    Ok(json!({
        "mayan_atomic_s": mayan_atomic_s,
        "in_epoch_segment": in_epoch,
        "calendar_solar_year_index": calendar_solar_year_index,
        "solar_year_cycle_index": sy_row.and_then(|r| r.get("cycle_index").and_then(Value::as_i64)),
        "lunar_month_index": lunar_month_row.and_then(|r| r.get("cycle_index").and_then(Value::as_i64)),
        "zodiac_sign": zw_row.as_ref().and_then(|r| r.get("sign").and_then(Value::as_str)),
        "zodiac_window_index": zw_row.as_ref().and_then(|r| r.get("zodiac_window_index").and_then(Value::as_i64)),
        "season_label": label_at_events(seasonal_events, mayan_atomic_s),
        "lunar_phase_label": label_at_events(lunar_events, mayan_atomic_s),
    }))
}

fn frozen_calendar_snapshot(mayan_atomic_s: f64) -> Result<Value, String> {
    let lookup = frozen_graph_lookup(mayan_atomic_s)?;
    let ti = &pack().temporal_index;
    let position = json!({
        "mayan_atomic_s": mayan_atomic_s,
        "calendar_model_id": ti.get("calendar_model_id"),
        "cosmology_version": ti.get("cosmology_version"),
        "active_solar_sign": lookup.get("zodiac_sign"),
        "active_season": lookup.get("season_label"),
        "lunar_phase_label": lookup.get("lunar_phase_label"),
        "metadata": {
            "calendar_solar_year_index": lookup.get("calendar_solar_year_index"),
            "in_epoch_segment": lookup.get("in_epoch_segment"),
            "solar_year_cycle_index": lookup.get("solar_year_cycle_index"),
            "lunar_month_index": lookup.get("lunar_month_index"),
            "zodiac_window_index": lookup.get("zodiac_window_index"),
        }
    });
    Ok(json!({
        "mayan_atomic_s": mayan_atomic_s,
        "temporal_state": {
            "position": position,
            "structure": ti.get("structure"),
            "placeholder": false
        },
        "lookup": lookup,
        "zodiac_window_index": lookup.get("zodiac_window_index"),
        "calendar_solar_year_index": lookup.get("calendar_solar_year_index"),
    }))
}

fn first_zodiac_window_in_year(calendar_solar_year_index: i64) -> Option<i64> {
    let map = pack()
        .temporal_index
        .get("zodiac_window_map")?
        .as_array()?;
    for row in map {
        if row.get("calendar_solar_year_index").and_then(Value::as_i64) == Some(calendar_solar_year_index)
        {
            return row.get("zodiac_window_index").and_then(Value::as_i64);
        }
    }
    None
}

fn resolve_calendar_month(params: &Map<String, Value>) -> Result<Value, String> {
    if let Some(index) = param_i64(params, "zodiac_window_index") {
        return panel_at(index);
    }
    let t = param_f64(params, "t").ok_or_else(|| "calendar.month requires zodiac_window_index or t".to_string())?;
    let snap = frozen_calendar_snapshot(t)?;
    let idx = snap
        .get("zodiac_window_index")
        .and_then(Value::as_i64)
        .ok_or_else(|| format!("No zodiac window at t={t}"))?;
    panel_at(idx)
}

fn resolve_navigate_month(params: &Map<String, Value>) -> Result<Value, String> {
    let index = param_i64(params, "zodiac_window_index")
        .ok_or_else(|| "calendar.navigate.month requires zodiac_window_index".to_string())?;
    let direction = param_i64(params, "direction")
        .ok_or_else(|| "calendar.navigate.month requires direction".to_string())?;
    let count = pack().zodiac_window_count as i64;
    let target = (index + direction).clamp(0, count - 1);
    let panel = panel_at(target)?;
    let mid = panel_mid(&panel).unwrap_or(0.0);
    Ok(json!({
        "zodiac_window_index": target,
        "mayan_atomic_s": mid,
        "month_panel": panel
    }))
}

fn resolve_navigate_year(params: &Map<String, Value>) -> Result<Value, String> {
    let index = param_i64(params, "zodiac_window_index")
        .ok_or_else(|| "calendar.navigate.year requires zodiac_window_index".to_string())?;
    let direction = param_i64(params, "direction")
        .ok_or_else(|| "calendar.navigate.year requires direction".to_string())?;

    let map = pack()
        .temporal_index
        .get("zodiac_window_map")
        .and_then(Value::as_array)
        .ok_or_else(|| "missing zodiac_window_map".to_string())?;
    let window = map
        .get(index as usize)
        .ok_or_else(|| format!("invalid zodiac_window_index: {index}"))?;
    let start = window.get("start_mayan_atomic_s").and_then(Value::as_f64).unwrap_or(0.0);
    let end = window.get("end_mayan_atomic_s").and_then(Value::as_f64).unwrap_or(0.0);
    let mid = (start + end) * 0.5;
    let snap = frozen_calendar_snapshot(mid)?;
    let year = snap
        .get("calendar_solar_year_index")
        .and_then(Value::as_i64);
    let (target_idx, target_year) = match year {
        None => {
            let panel = panel_at(index)?;
            return Ok(json!({
                "zodiac_window_index": index,
                "mayan_atomic_s": panel_mid(&panel).unwrap_or(mid),
                "month_panel": panel
            }));
        }
        Some(y) => {
            let target_year = y + direction;
            let found = if target_year < 0 {
                Some(0)
            } else {
                first_zodiac_window_in_year(target_year)
            };
            let idx = found.unwrap_or(index);
            (idx, target_year)
        }
    };
    let panel = panel_at(target_idx)?;
    let t_mid = panel_mid(&panel).unwrap_or(mid);
    Ok(json!({
        "zodiac_window_index": target_idx,
        "calendar_solar_year_index": target_year,
        "mayan_atomic_s": t_mid,
        "month_panel": panel
    }))
}

fn resolve_live_mayan_atomic_s() -> f64 {
    engine_time::resolve_current_mayan_atomic_s()
}

/// Mirror Python PanelProvider.resolve_now() — live t then artifact compose.
fn resolve_now() -> Result<Value, String> {
    let t = resolve_live_mayan_atomic_s();
    let snap = frozen_calendar_snapshot(t)?;
    let idx = snap
        .get("zodiac_window_index")
        .and_then(Value::as_i64)
        .ok_or_else(|| format!("No zodiac window at t={t}"))?;
    let panel = panel_at(idx)?;
    Ok(json!({
        "mayan_atomic_s": t,
        "zodiac_window_index": idx,
        "calendar_solar_year_index": snap.get("calendar_solar_year_index"),
        "snapshot": snap,
        "month_panel": panel,
    }))
}

fn resolve_calendar_snapshot(params: &Map<String, Value>) -> Result<Value, String> {
    let t = match param_f64(params, "t") {
        Some(v) => v,
        None => resolve_live_mayan_atomic_s(),
    };
    frozen_calendar_snapshot(t)
}

fn resolve_calendar_zodiac(params: &Map<String, Value>) -> Result<Value, String> {
    let t = param_f64(params, "t").ok_or_else(|| "calendar.zodiac requires t".to_string())?;
    let idx = zodiac_row_at(t)
        .and_then(|r| r.get("zodiac_window_index").and_then(Value::as_i64))
        .ok_or_else(|| format!("No zodiac window at t={t}"))?;
    let mut panel = panel_at(idx)?;
    if let Some(obj) = panel.as_object_mut() {
        obj.insert("mayan_atomic_s".into(), json!(t));
    }
    Ok(panel)
}

const SIGN_NAMES: &[&str] = &[
    "aries",
    "taurus",
    "gemini",
    "cancer",
    "leo",
    "virgo",
    "libra",
    "scorpio",
    "sagittarius",
    "capricorn",
    "aquarius",
    "pisces",
];

fn month_from_sign(sign: &str) -> Option<i64> {
    let lower = sign.to_ascii_lowercase();
    SIGN_NAMES
        .iter()
        .position(|&name| name == lower)
        .map(|idx| (idx as i64) + 1)
}

fn cell_containing_in_panel(panel: &Value, mayan_atomic_s: f64) -> Option<Value> {
    let weeks = panel.get("lunar_weeks")?.as_array()?;
    for week in weeks {
        let days = week.get("days")?.as_array()?;
        for cell in days {
            if cell.get("is_padding").and_then(Value::as_bool).unwrap_or(false) {
                continue;
            }
            let start = cell.get("start_mayan_atomic_s")?.as_f64()?;
            let end = cell.get("end_mayan_atomic_s")?.as_f64()?;
            if start <= mayan_atomic_s && mayan_atomic_s < end {
                return Some(cell.clone());
            }
        }
    }
    None
}

fn cell_containing_in_panels(mayan_atomic_s: f64) -> Option<Value> {
    for panel in &pack().month_panels {
        if let Some(cell) = cell_containing_in_panel(panel, mayan_atomic_s) {
            return Some(cell);
        }
    }
    None
}

/// Canonical AST authority — mirrors Python `resolve_ast_calendar_frozen`.
pub fn resolve_ast_calendar_frozen(mayan_atomic_s: f64) -> Result<Value, String> {
    let lookup = frozen_graph_lookup(mayan_atomic_s)?;
    let year = lookup
        .get("calendar_solar_year_index")
        .and_then(Value::as_i64)
        .ok_or_else(|| format!("no calendar_solar_year_index at t={mayan_atomic_s}"))?;

    let cell = cell_containing_in_panels(mayan_atomic_s)
        .ok_or_else(|| format!("no calendar cell at t={mayan_atomic_s}"))?;
    let day = cell
        .get("day_ordinal")
        .and_then(Value::as_i64)
        .ok_or_else(|| format!("cell missing day_ordinal at t={mayan_atomic_s}"))?;

    let sign = cell
        .get("zodiac_sign")
        .and_then(Value::as_str)
        .or_else(|| lookup.get("zodiac_sign").and_then(Value::as_str));
    let month = sign
        .and_then(month_from_sign)
        .ok_or_else(|| format!("no zodiac month at t={mayan_atomic_s}"))?;

    let panel_index = lookup.get("zodiac_window_index").and_then(Value::as_i64);

    Ok(json!({
        "day": day,
        "month": month,
        "year": year,
        "ordinal": day,
        "panel_index": panel_index,
    }))
}

fn resolve_calendar_ast(params: &Map<String, Value>) -> Result<Value, String> {
    let t = match param_f64(params, "t") {
        Some(v) => v,
        None => resolve_live_mayan_atomic_s(),
    };
    resolve_ast_calendar_frozen(t)
}

pub fn resolve_calendar(op: &str, params: &Map<String, Value>) -> Result<Value, String> {
    match op {
        "calendar.now" => resolve_now(),
        "calendar.registry" => Ok(pack().registry.clone()),
        "calendar.month" => resolve_calendar_month(params),
        "calendar.navigate.month" => resolve_navigate_month(params),
        "calendar.navigate.year" => resolve_navigate_year(params),
        "calendar.snapshot" => resolve_calendar_snapshot(params),
        "calendar.zodiac" => resolve_calendar_zodiac(params),
        "calendar.ast" => resolve_calendar_ast(params),
        _ => Err(format!("unknown calendar op: {op}")),
    }
}

pub fn is_calendar_op(op: &str) -> bool {
    op.starts_with("calendar")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pack_loads_full_domain() {
        let pack = pack();
        assert_eq!(pack.zodiac_window_count, 444);
        assert_eq!(pack.month_panels.len(), 444);
    }

    #[test]
    fn month_panel_zero_and_last_resolve() {
        let p0 = resolve_calendar("calendar.month", &Map::from_iter([(
            "zodiac_window_index".into(),
            json!(0),
        )]))
        .expect("index 0");
        assert!(p0.get("header").is_some());

        let p443 = resolve_calendar(
            "calendar.month",
            &Map::from_iter([("zodiac_window_index".into(), json!(443))]),
        )
        .expect("index 443");
        assert!(p443.get("header").is_some());
    }

    #[test]
    fn calendar_now_is_live_compose_not_pack_fixture() {
        let result = resolve_calendar("calendar.now", &Map::new()).expect("calendar.now");
        assert!(result.get("mayan_atomic_s").is_some());
        assert!(result.get("month_panel").is_some());
        assert!(result.get("snapshot").is_some());
    }

    #[test]
    fn navigate_multi_hop_from_anchor() {
        let mut index = 162_i64;
        for _ in 0..3 {
            let result = resolve_calendar(
                "calendar.navigate.month",
                &Map::from_iter([
                    ("zodiac_window_index".into(), json!(index)),
                    ("direction".into(), json!(-1)),
                ]),
            )
            .expect("navigate");
            index = result
                .get("zodiac_window_index")
                .and_then(Value::as_i64)
                .unwrap();
        }
        assert_eq!(index, 159);
    }

    #[test]
    fn calendar_ast_resolves_at_certified_t() {
        let t = 631_152_000.0;
        let ast = resolve_calendar("calendar.ast", &Map::from_iter([("t".into(), json!(t))]))
            .expect("calendar.ast");
        assert_eq!(ast.get("day").and_then(Value::as_i64), Some(1));
        assert_eq!(ast.get("month").and_then(Value::as_i64), Some(10));
        assert_eq!(ast.get("year").and_then(Value::as_i64), Some(20));
        assert_eq!(ast.get("ordinal").and_then(Value::as_i64), Some(1));
    }
}
