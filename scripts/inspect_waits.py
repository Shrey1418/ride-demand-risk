import duckdb

from ride_risk.utils import load_config, project_root

config = load_config()
raw_dir = project_root() / config["paths"]["raw_dir"]
con = duckdb.connect()

for month in config["data"]["months"]:
    name = f"{config['data']['file_prefix']}_{month}.parquet"
    path = (raw_dir / name).as_posix()
    print(f"\n=== {month}: wait = pickup - request (seconds) ===")

    by_company = con.sql(f"""
        WITH t AS (
            SELECT hvfhs_license_num AS company,
                   date_diff('second', request_datetime, pickup_datetime) AS wait_s
            FROM read_parquet('{path}')
        )
        SELECT company,
               count(*) AS trips,
               round(100 * avg((wait_s < 0)::INT), 2) AS pct_negative,
               min(wait_s) AS min_wait,
               quantile_cont(wait_s, 0.5) FILTER (WHERE wait_s < 0) AS median_negative,
               quantile_cont(wait_s, 0.5) FILTER (WHERE wait_s >= 0) AS p50,
               quantile_cont(wait_s, 0.9) FILTER (WHERE wait_s >= 0) AS p90,
               quantile_cont(wait_s, 0.99) FILTER (WHERE wait_s >= 0) AS p99,
               max(wait_s) AS max_wait,
               sum((wait_s > 3600)::INT) AS over_1h
        FROM t
        GROUP BY company
        ORDER BY trips DESC
    """).df()
    print(by_company.to_string(index=False))

    edges = con.sql(f"""
        SELECT
            sum((date_trunc('month', request_datetime)
                 < date_trunc('month', pickup_datetime))::INT) AS requested_prev_month,
            sum((date_trunc('month', request_datetime)
                 > date_trunc('month', pickup_datetime))::INT) AS requested_next_month,
            sum((on_scene_datetime IS NULL)::INT) AS null_on_scene
        FROM read_parquet('{path}')
    """).df()
    print(edges.T.to_string(header=False))
