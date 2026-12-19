with bounds as (
    select
        date_trunc('day', min(pickup_datetime)) as start_ts,
        date_trunc('day', max(pickup_datetime)) as end_ts
    from {{ ref('stg_hvfhv_trips') }}
),

hours as (
    select unnest(generate_series(start_ts, end_ts - interval 1 hour, interval 1 hour)) as hour_ts
    from bounds
),

zones as (
    select LocationID as zone_id
    from {{ ref('taxi_zone_lookup') }}
    where LocationID not in (264, 265)
)

select
    h.hour_ts,
    z.zone_id,
    dayofweek(h.hour_ts) * 24 + hour(h.hour_ts) as hour_of_week,
    coalesce(a.requests, 0) as requests,
    coalesce(a.valid_wait_trips, 0) as valid_wait_trips,
    a.avg_wait_s,
    a.p90_wait_s,
    a.long_wait_share,
    a.shared_share,
    a.driver_pay_per_min
from hours as h
cross join zones as z
left join {{ ref('int_zone_hour_agg') }} as a
    on a.hour_ts = h.hour_ts
   and a.zone_id = z.zone_id
