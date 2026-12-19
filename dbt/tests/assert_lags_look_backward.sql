select f.hour_ts, f.zone_id
from {{ ref('fct_zone_hour') }} as f
left join {{ ref('int_zone_hour_demand') }} as p1
    on p1.zone_id = f.zone_id and p1.hour_ts = f.hour_ts - interval 1 hour
left join {{ ref('int_zone_hour_demand') }} as p168
    on p168.zone_id = f.zone_id and p168.hour_ts = f.hour_ts - interval 168 hour
where f.requests_lag_1h is distinct from p1.requests
   or f.requests_lag_168h is distinct from p168.requests
