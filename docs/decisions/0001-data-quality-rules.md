# ADR: Data quality rules for HVFHV trips

Status: accepted (2026-12-19)

## Context
Jan and Feb 2024 files were profiled. About 1% of trips have pickup before request
(Uber 0.65%, Lyft 1.8-2.1%, Lyft median -900 s). Valid waits: median ~4 min,
p90 ~7-8 min, p99 ~13-15 min. Waits over 1 hour: a few hundred per month, max 20 h.
Only ~1,000 trips per file were requested in the previous month.

## Decisions
1. Demand = all trips, bucketed by request hour (negative-wait trips are real requests).
2. Wait metrics use only trips with 0 <= wait <= 3600 seconds.
3. Rows with trip_time <= 0 or dropoff before pickup go to a rejects table.
4. The last day of the full window is excluded from modeling (its late-night requests are picked up in the next, not-yet-loaded month file). The first day is kept.
5. on_scene_datetime is not used for labels: it is present for Uber but looks missing for Lyft.

## Consequences
Wait metrics ignore about 1% of trips, more for Lyft. A sensitivity check without
Lyft's negative-wait trips will be reported. Unfulfilled requests are not in the data.

