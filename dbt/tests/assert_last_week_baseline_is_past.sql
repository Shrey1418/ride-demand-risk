select f.hour_ts, f.zone_id
from {{ ref('fct_zone_hour') }} as f
inner join {{ ref('int_zone_hour_demand') }} as tgt
    on tgt.zone_id = f.zone_id
   and tgt.hour_ts = f.hour_ts + interval {{ var('lead_hours') }} hour
left join {{ ref('int_zone_hour_label') }} as wk
    on wk.zone_id = f.zone_id
   and wk.hour_ts = tgt.hour_ts - interval 168 hour
where f.target_risk_last_week is distinct from wk.is_high_risk
