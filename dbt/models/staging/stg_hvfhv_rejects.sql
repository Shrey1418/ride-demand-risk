select
    strftime(pickup_datetime, '%Y-%m') as pickup_month,
    case
        when trip_time <= 0 then 'non_positive_trip_time'
        else 'dropoff_not_after_pickup'
    end as reject_reason,
    count(*) as rows_rejected
from read_parquet('{{ var("raw_glob") }}')
where trip_time <= 0
   or dropoff_datetime <= pickup_datetime
group by 1, 2
