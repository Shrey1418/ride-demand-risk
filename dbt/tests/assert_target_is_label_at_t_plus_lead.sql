select f.hour_ts, f.zone_id, f.target_high_risk, l.is_high_risk as label_at_target_hour
from {{ ref('fct_zone_hour') }} as f
left join {{ ref('int_zone_hour_label') }} as l
    on l.zone_id = f.zone_id
   and l.hour_ts = f.hour_ts + interval {{ var('lead_hours') }} hour
where f.target_high_risk is distinct from l.is_high_risk
