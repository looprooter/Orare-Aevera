from CALENDAR.api import CalendarQueryAPI
from CALENDAR.swas_reconciler.week_builder import _build_swas_v1_week_model
from CALENDAR.swas_reconciler.v2_reconciler import apply_swas_v2_reconciliation

api = CalendarQueryAPI()
v1 = _build_swas_v1_week_model(api.calendar_registry.calendar_days, api.cache.event_graphs)
print("v1 hist", dict(v1.diagnostics.week_length_histogram))
for w in list(v1.weeks)[:5]:
    print("v1 week", w.week_id, "len", w.length)
for w in v1.weeks:
    if w.length == 11:
        print("v1 11-day at", w.week_id)
    if w.length == 1:
        print("v1 1-day at", w.week_id, "neighbors:", end=" ")
        i = w.week_id
        if i > 0:
            print("L", v1.weeks[i - 1].length, end=" ")
        if i + 1 < len(v1.weeks):
            print("R", v1.weeks[i + 1].length, end=" ")
        print()

v2, res = apply_swas_v2_reconciliation(v1)
print("v2 hist", dict(v2.diagnostics.week_length_histogram))
print("passes", res.passes_run, "transfers", len(res.transfers))
for w in v2.weeks:
    if w.length > 8 or w.length < 3:
        i = w.week_id
        neigh = []
        if i > 0:
            neigh.append(("L", v2.weeks[i - 1].length))
        if i + 1 < len(v2.weeks):
            neigh.append(("R", v2.weeks[i + 1].length))
        starts = [d.start_mayan_atomic_s for d in w.si_day_members]
        print(
            f"v2 anomaly week {i} len {w.length} neighbors {neigh} sorted={starts == sorted(starts)}"
        )
