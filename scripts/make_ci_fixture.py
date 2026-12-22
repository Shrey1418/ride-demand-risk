import sys
from pathlib import Path

import duckdb

out_dir = Path(sys.argv[1])
out_dir.mkdir(parents=True, exist_ok=True)
path = (out_dir / "fhvhv_tripdata_2024-01.parquet").as_posix()

con = duckdb.connect()
con.execute(
    f"""
    COPY (
        WITH normal AS (
            SELECT z AS zone, h, k, 240 + (k % 5) * 30 AS wait_s
            FROM range(1, 7) AS a(z), range(0, 672) AS b(h), range(0, 25) AS c(k)
        ),
        surge AS (
            SELECT 3 AS zone, 522 AS h, 25 + k AS k, 1200 + (k % 5) * 30 AS wait_s
            FROM range(0, 60) AS c(k)
        ),
        trips AS (
            SELECT * FROM normal
            UNION ALL
            SELECT * FROM surge
        ),
        timed AS (
            SELECT
                *,
                TIMESTAMP '2024-01-01 00:00:00'
                    + to_hours(h::BIGINT)
                    + to_minutes((k % 60)::BIGINT) AS req
            FROM trips
        )
        SELECT
            CASE WHEN k % 3 = 0 THEN 'HV0005' ELSE 'HV0003' END AS hvfhs_license_num,
            req AS request_datetime,
            req + to_seconds(wait_s::BIGINT) AS pickup_datetime,
            req + to_seconds((wait_s + 600 + k)::BIGINT) AS dropoff_datetime,
            zone::INTEGER AS PULocationID,
            ((zone % 6) + 1)::INTEGER AS DOLocationID,
            2.5::DOUBLE AS trip_miles,
            (600 + k)::BIGINT AS trip_time,
            15.0::DOUBLE AS base_passenger_fare,
            10.0::DOUBLE AS driver_pay,
            'N' AS shared_request_flag,
            'N' AS wav_request_flag
        FROM timed
    ) TO '{path}' (FORMAT PARQUET)
    """
)
rows = con.execute(f"SELECT count(*) FROM read_parquet('{path}')").fetchone()[0]
print(f"fixture rows: {rows}")
