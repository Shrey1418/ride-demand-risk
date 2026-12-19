select hour_ts, zone_id, count(*) as n
from {{ ref('int_zone_hour_demand') }}
group by 1, 2
having count(*) > 1
