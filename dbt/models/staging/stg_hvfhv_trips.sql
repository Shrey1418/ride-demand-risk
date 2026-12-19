select
    hvfhs_license_num as company_code,
    request_datetime,
    pickup_datetime,
    dropoff_datetime,
    PULocationID as pickup_zone_id,
    DOLocationID as dropoff_zone_id,
    trip_miles,
    trip_time as trip_seconds,
    base_passenger_fare,
    driver_pay,
    shared_request_flag = 'Y' as is_shared_request,
    wav_request_flag = 'Y' as is_wav_request,
    date_diff('second', request_datetime, pickup_datetime) as wait_seconds,
    date_diff('second', request_datetime, pickup_datetime) between 0 and 3600 as wait_is_valid
from read_parquet('{{ var("raw_glob") }}')
where trip_time > 0
  and dropoff_datetime > pickup_datetime
