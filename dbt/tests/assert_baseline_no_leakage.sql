with expected as (
    select
        d.hour_ts,
        d.zone_id,
        avg(p.requests) as expected_mean
    from {{ ref('int_zone_hour_demand') }} as d
    cross join range(1, {{ var('baseline_weeks') }} + 1) as w(k)
    inner join {{ ref('int_zone_hour_demand') }} as p
        on p.zone_id = d.zone_id
       and p.hour_ts = d.hour_ts - to_days((w.k * 7)::int)
    group by 1, 2
)

select b.hour_ts, b.zone_id, b.baseline_mean, e.expected_mean
from {{ ref('int_zone_hour_baseline') }} as b
inner join expected as e
    on e.hour_ts = b.hour_ts
   and e.zone_id = b.zone_id
where abs(b.baseline_mean - e.expected_mean) > 0.000001
