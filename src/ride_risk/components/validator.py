import sys

import duckdb

from ride_risk.exception import RideRiskException
from ride_risk.logger import logging
from ride_risk.utils import load_config, project_root

REQUIRED_COLUMNS = {
    "hvfhs_license_num": "VARCHAR",
    "request_datetime": "TIMESTAMP",
    "pickup_datetime": "TIMESTAMP",
    "dropoff_datetime": "TIMESTAMP",
    "PULocationID": "INTEGER",
    "DOLocationID": "INTEGER",
    "trip_miles": "DOUBLE",
    "trip_time": "BIGINT",
    "base_passenger_fare": "DOUBLE",
    "driver_pay": "DOUBLE",
    "shared_request_flag": "VARCHAR",
    "wav_request_flag": "VARCHAR",
}


def check_schema(con, path: str) -> list[str]:
    rows = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{path}')").fetchall()
    actual = {row[0]: row[1] for row in rows}
    problems = []
    for col, dtype in REQUIRED_COLUMNS.items():
        if col not in actual:
            problems.append(f"missing column {col}")
        elif actual[col] != dtype:
            problems.append(f"{col}: expected {dtype}, got {actual[col]}")
    return problems


def validate_file(path: str, month: str, rules: dict) -> dict:
    try:
        con = duckdb.connect()
        problems = check_schema(con, path)
        if problems:
            raise ValueError("; ".join(problems))

        total_rows, outside_frac, negative_frac = con.execute(f"""
            SELECT count(*),
                   avg((strftime(pickup_datetime, '%Y-%m') <> '{month}')::INT),
                   avg((pickup_datetime < request_datetime)::INT)
            FROM read_parquet('{path}')
        """).fetchone()

        outside_pct = 100 * outside_frac
        negative_pct = 100 * negative_frac
        if total_rows < rules["min_rows"]:
            problems.append(f"only {total_rows} rows")
        if outside_pct > rules["max_outside_month_pct"]:
            problems.append(f"{outside_pct:.3f}% pickups outside {month}")
        if negative_pct > rules["max_negative_wait_pct"]:
            problems.append(f"{negative_pct:.2f}% negative waits")
        if problems:
            raise ValueError("; ".join(problems))

        report = {
            "month": month,
            "total_rows": total_rows,
            "outside_month_pct": round(outside_pct, 4),
            "negative_wait_pct": round(negative_pct, 3),
            "problems": problems,
        }
        logging.info("Validation passed: %s", report)
        return report
    except Exception as e:
        raise RideRiskException(e, sys) from e


def validate_month(month: str) -> dict:
    config = load_config()
    raw_dir = project_root() / config["paths"]["raw_dir"]
    name = f"{config['data']['file_prefix']}_{month}.parquet"
    return validate_file((raw_dir / name).as_posix(), month, config["validation"])


if __name__ == "__main__":
    for m in load_config()["data"]["months"]:
        validate_month(m)
