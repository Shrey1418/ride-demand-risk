select
    hour_ts,
    zone_id,
    hour_of_week,
    requests,
    valid_wait_trips,
    avg_wait_s,
    p90_wait_s,
    long_wait_share,
    shared_share,
    driver_pay_per_min,
    baseline_mean,
    baseline_std,
    baseline_p90_wait,
    baseline_n,
    case
        when baseline_n < {{ var('baseline_weeks') }} then null
        when requests >= {{ var('min_requests') }}
         and valid_wait_trips >= {{ var('min_valid_wait_trips') }}
         and requests >= baseline_mean + {{ var('surge_sd') }} * baseline_std
         and p90_wait_s >= {{ var('wait_ratio') }} * baseline_p90_wait
        then 1
        else 0
    end as is_high_risk
from {{ ref('int_zone_hour_baseline') }}
