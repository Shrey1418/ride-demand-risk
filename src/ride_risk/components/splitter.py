import pandas as pd


def time_split(
    df: pd.DataFrame,
    val_start: str,
    test_start: str,
    end: str,
    lead_hours: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    gap = pd.Timedelta(hours=lead_hours)
    val_start, test_start, end = (pd.Timestamp(x) for x in (val_start, test_start, end))
    hours = df["hour_ts"]
    train = df[hours < val_start - gap]
    val = df[(hours >= val_start) & (hours < test_start - gap)]
    test = df[(hours >= test_start) & (hours < end - gap)]
    return train, val, test
