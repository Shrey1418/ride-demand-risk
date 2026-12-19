with dense as (
    select sum(requests) as n from {{ ref('int_zone_hour_demand') }}
),

agg as (
    select sum(requests) as n
    from {{ ref('int_zone_hour_agg') }}
    where zone_id not in (264, 265)
      and hour_ts >= (select min(hour_ts) from {{ ref('int_zone_hour_demand') }})
      and hour_ts <= (select max(hour_ts) from {{ ref('int_zone_hour_demand') }})
)

select dense.n as dense_total, agg.n as agg_total
from dense, agg
where dense.n <> agg.n
