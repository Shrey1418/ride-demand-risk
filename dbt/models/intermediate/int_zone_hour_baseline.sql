select
    *,
    avg(requests) over w as baseline_mean,
    stddev_samp(requests) over w as baseline_std,
    avg(p90_wait_s) over w as baseline_p90_wait,
    count(*) over w as baseline_n
from {{ ref('int_zone_hour_demand') }}
window w as (
    partition by zone_id, hour_of_week
    order by hour_ts
    rows between {{ var('baseline_weeks') }} preceding and 1 preceding
)
