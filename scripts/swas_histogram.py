from collections import defaultdict

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.swas_reconciler.week_builder import (
    _build_swas_v1_week_model,
    build_swas_week_model,
)

api = CalendarQueryAPI()
cal = api.calendar_registry
graphs = api.cache.event_graphs
v1 = _build_swas_v1_week_model(cal.calendar_days, graphs)
model = build_swas_week_model(cal.calendar_days, graphs)
idx = defaultdict(int)
for d in cal.calendar_days:
    if d.lunar_week_index >= 0:
        idx[d.lunar_week_index] += 1
ih = defaultdict(int)
for c in idx.values():
    ih[c] += 1
print("INDEXER", dict(sorted(ih.items())))
print("SWAS_V1", dict(sorted(v1.diagnostics.week_length_histogram.items())))
print("SWAS_V2", dict(sorted(model.diagnostics.week_length_histogram.items())))
print("tie_breaks", v1.diagnostics.tie_break_count)
