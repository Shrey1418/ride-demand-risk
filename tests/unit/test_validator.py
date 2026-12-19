import duckdb
import pytest

from ride_risk.components.validator import validate_file
from ride_risk.exception import RideRiskException

RULES = {"min_rows": 1, "max_outside_month_pct": 0.1, "max_negative_wait_pct": 5}


def make_good_file(tmp_path) -> str:
    path = (tmp_path / "good.parquet").as_posix()
    duckdb.execute(f"""
        COPY (
            SELECT 'HV0003' AS hvfhs_license_num,
                   TIMESTAMP '2024-01-05 10:00:00' AS request_datetime,
                   TIMESTAMP '2024-01-05 10:04:00' AS pickup_datetime,
                   TIMESTAMP '2024-01-05 10:20:00' AS dropoff_datetime,
                   100::INTEGER AS PULocationID,
                   200::INTEGER AS DOLocationID,
                   2.5::DOUBLE AS trip_miles,
                   960::BIGINT AS trip_time,
                   15.0::DOUBLE AS base_passenger_fare,
                   10.0::DOUBLE AS driver_pay,
                   'N' AS shared_request_flag,
                   'N' AS wav_request_flag
        ) TO '{path}' (FORMAT PARQUET)
    """)
    return path


def test_good_file_passes(tmp_path):
    report = validate_file(make_good_file(tmp_path), "2024-01", RULES)
    assert report["total_rows"] == 1
    assert report["problems"] == []


def test_missing_column_fails(tmp_path):
    good = make_good_file(tmp_path)
    bad = (tmp_path / "bad.parquet").as_posix()
    duckdb.execute(f"""
        COPY (SELECT * EXCLUDE (driver_pay) FROM read_parquet('{good}'))
        TO '{bad}' (FORMAT PARQUET)
    """)
    with pytest.raises(RideRiskException):
        validate_file(bad, "2024-01", RULES)


def test_wrong_month_fails(tmp_path):
    with pytest.raises(RideRiskException):
        validate_file(make_good_file(tmp_path), "2024-02", RULES)
