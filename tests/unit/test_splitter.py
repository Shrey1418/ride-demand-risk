import pandas as pd

from ride_risk.components.splitter import time_split


def test_purge_gap_and_boundaries():
    hours = pd.date_range("2024-05-31 20:00", "2024-07-01 03:00", freq="h")
    df = pd.DataFrame({"hour_ts": hours})
    train, val, test = time_split(df, "2024-06-01", "2024-07-01", "2024-08-31", 2)

    assert train["hour_ts"].max() == pd.Timestamp("2024-05-31 21:00")
    assert val["hour_ts"].min() == pd.Timestamp("2024-06-01 00:00")
    assert val["hour_ts"].max() == pd.Timestamp("2024-06-30 21:00")
    assert test["hour_ts"].min() == pd.Timestamp("2024-07-01 00:00")
    assert len(train) + len(val) + len(test) < len(df)
