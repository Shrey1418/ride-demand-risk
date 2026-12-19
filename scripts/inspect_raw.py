import duckdb

from ride_risk.utils import load_config, project_root

config = load_config()
raw_dir = project_root() / config["paths"]["raw_dir"]
con = duckdb.connect()

for month in config["data"]["months"]:
    name = f"{config['data']['file_prefix']}_{month}.parquet"
    path = (raw_dir / name).as_posix()
    print(f"\n=== {month} ===")

    schema = con.sql(f"DESCRIBE SELECT * FROM read_parquet('{path}')").df()
    print(schema[["column_name", "column_type"]].to_string(index=False))

    stats = con.sql(f"""
        SELECT
            count(*) AS total_rows,
            min(request_datetime) AS min_request,
            max(request_datetime) AS max_request,
            min(pickup_datetime) AS min_pickup,
            max(pickup_datetime) AS max_pickup,
            sum((request_datetime IS NULL)::INT) AS null_request,
            sum((pickup_datetime < request_datetime)::INT) AS pickup_before_request,
            sum((trip_time <= 0)::INT) AS bad_trip_time
        FROM read_parquet('{path}')
    """).df()
    print(stats.T.to_string(header=False))
