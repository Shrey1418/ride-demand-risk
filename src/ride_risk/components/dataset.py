import duckdb
import pandas as pd

from ride_risk.utils import load_config, project_root

BASELINE_COLS = [
    "is_high_risk_now",
    "target_risk_last_week",
    "target_risk_rate_prior_weeks",
]

FEATURES = [
    "zone_id",
    "requests",
    "valid_wait_trips",
    "p90_wait_s",
    "long_wait_share",
    "shared_share",
    "driver_pay_per_min",
    "baseline_mean",
    "baseline_std",
    "demand_zscore",
    "is_high_risk_now",
    "requests_lag_1h",
    "requests_lag_2h",
    "requests_lag_3h",
    "requests_lag_24h",
    "requests_lag_168h",
    "requests_roll3h",
    "p90_wait_lag_1h",
    "p90_wait_lag_2h",
    "p90_wait_lag_24h",
    "target_hour",
    "target_dow",
    "target_baseline_mean",
    "target_baseline_std",
    "target_baseline_p90_wait",
    "target_risk_last_week",
    "target_risk_rate_prior_weeks",
]


def load_frame() -> pd.DataFrame:
    config = load_config()
    db_path = (project_root() / config["paths"]["duckdb_path"]).as_posix()
    con = duckdb.connect(db_path, read_only=True)
    try:
        df = con.execute(
            "SELECT * FROM fct_zone_hour WHERE target_high_risk IS NOT NULL"
        ).df()
    finally:
        con.close()
    df = df.dropna(subset=BASELINE_COLS)
    df["target_hour"] = df["target_hour_of_week"] % 24
    df["target_dow"] = df["target_hour_of_week"] // 24
    df["zone_id"] = df["zone_id"].astype("category")
    return df.reset_index(drop=True)
