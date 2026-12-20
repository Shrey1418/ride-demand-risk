import pandas as pd

from ride_risk.components.evaluator import alert_budget_metrics


def test_alert_budget_known_answer():
    df = pd.DataFrame(
        {
            "hour_ts": pd.to_datetime(["2024-01-01 00:00"] * 3 + ["2024-01-01 01:00"] * 3),
            "target_high_risk": [1, 0, 0, 0, 0, 1],
            "score": [0.9, 0.5, 0.1, 0.2, 0.8, 0.1],
        }
    )
    out = alert_budget_metrics(df, "score", k=1)
    assert out["flagged"] == 2
    assert out["precision_at_k"] == 0.5
    assert out["recall_at_k"] == 0.5


def test_zero_scores_are_not_flagged():
    df = pd.DataFrame(
        {
            "hour_ts": pd.to_datetime(["2024-01-01 00:00"] * 3),
            "target_high_risk": [1, 0, 1],
            "score": [0.0, 0.0, 0.0],
        }
    )
    out = alert_budget_metrics(df, "score", k=2)
    assert out["flagged"] == 0
    assert out["recall_at_k"] == 0.0
