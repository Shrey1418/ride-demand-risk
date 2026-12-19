select
    date_trunc('hour', request_datetime) as hour_ts,
    pickup_zone_id as zone_id,
    count(*) as requests,
    count(*) filter (where wait_is_valid) as valid_wait_trips,
    avg(wait_seconds) filter (where wait_is_valid) as avg_wait_s,
    quantile_cont(wait_seconds, 0.9) filter (where wait_is_valid) as p90_wait_s,
    avg((wait_seconds > 600)::int) filter (where wait_is_valid) as long_wait_share,
    avg(is_shared_request::int) as shared_share,
    sum(driver_pay) / nullif(sum(trip_seconds) / 60.0, 0) as driver_pay_per_min
from {{ ref('stg_hvfhv_trips') }}
group by 1, 2
