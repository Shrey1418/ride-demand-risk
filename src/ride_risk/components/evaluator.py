import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score


def alert_budget_metrics(df: pd.DataFrame, score_col: str, k: int, seed: int = 0) -> dict:
    d = df[["hour_ts", "target_high_risk", score_col]].copy()
    d["tie"] = np.random.default_rng(seed).random(len(d))
    d = d.sort_values(["hour_ts", score_col, "tie"], ascending=[True, False, False])
    d["rank"] = d.groupby("hour_ts").cumcount()
    flagged = d[(d["rank"] < k) & (d[score_col] > 0)]

    true_pos = int(flagged["target_high_risk"].sum())
    positives = int(d["target_high_risk"].sum())
    n_flagged = len(flagged)
    return {
        "flagged": n_flagged,
        "precision_at_k": true_pos / n_flagged if n_flagged else 0.0,
        "recall_at_k": true_pos / positives if positives else 0.0,
    }


def evaluate_scores(df: pd.DataFrame, score_col: str, k: int) -> dict:
    y = df["target_high_risk"].astype(int)
    result = {
        "rows": len(df),
        "base_rate_pct": round(float(100 * y.mean()), 2),
        "pr_auc": round(float(average_precision_score(y, df[score_col])), 4),
    }
    result.update(alert_budget_metrics(df, score_col, k))
    return result
