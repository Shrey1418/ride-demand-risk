select
    hour_ts,
    zone_id,
    requests,
    valid_wait_trips,
    p90_wait_s,
    long_wait_share,
    shared_share,
    driver_pay_per_min,
    baseline_mean,
    baseline_std,
    (requests - baseline_mean) / nullif(baseline_std, 0) as demand_zscore,
    is_high_risk as is_high_risk_now,
    lag(requests, 1) over zone_w as requests_lag_1h,
    lag(requests, 2) over zone_w as requests_lag_2h,
    lag(requests, 3) over zone_w as requests_lag_3h,
    lag(requests, 24) over zone_w as requests_lag_24h,
    lag(requests, 168) over zone_w as requests_lag_168h,
    avg(requests) over (
        partition by zone_id order by hour_ts
        rows between 2 preceding and current row
    ) as requests_roll3h,
    lag(p90_wait_s, 1) over zone_w as p90_wait_lag_1h,
    lag(p90_wait_s, 2) over zone_w as p90_wait_lag_2h,
    lag(p90_wait_s, 24) over zone_w as p90_wait_lag_24h,
    lead(hour_of_week, {{ var('lead_hours') }}) over zone_w as target_hour_of_week,
    lead(baseline_mean, {{ var('lead_hours') }}) over zone_w as target_baseline_mean,
    lead(baseline_std, {{ var('lead_hours') }}) over zone_w as target_baseline_std,
    lead(baseline_p90_wait, {{ var('lead_hours') }}) over zone_w as target_baseline_p90_wait,
    lead(risk_last_week, {{ var('lead_hours') }}) over zone_w as target_risk_last_week,
    lead(risk_rate_prior_weeks, {{ var('lead_hours') }}) over zone_w as target_risk_rate_prior_weeks,
    lead(is_high_risk, {{ var('lead_hours') }}) over zone_w as target_high_risk
from {{ ref('int_zone_hour_label') }}
window zone_w as (partition by zone_id order by hour_ts)

