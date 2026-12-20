import pandas as pd

from ride_risk.components.evaluator import alert_budget_metrics
from ride_risk.utils import load_config, project_root

config = load_config()
cap = config["modeling"]["alert_budget"]
test_start = pd.Timestamp(config["split"]["test_start"])
out_dir = project_root() / config["paths"]["artifacts_dir"]
df = pd.read_parquet(out_dir / "predictions.parquet")

parts = {
    "val": df[df["hour_ts"] < test_start],
    "test": df[df["hour_ts"] >= test_start],
}


def top_n_with_cap(part: pd.DataFrame, score_col: str, n: int, cap: int) -> pd.DataFrame:
    ranked = part.sort_values(["hour_ts", score_col], ascending=[True, False]).copy()
    ranked["hour_rank"] = ranked.groupby("hour_ts").cumcount()
    eligible = ranked[ranked["hour_rank"] < cap]
    return eligible.nlargest(n, score_col)


rows = []
for split_name, part in parts.items():
    hours = part["hour_ts"].nunique()
    positives = int(part["target_high_risk"].sum())
    base_rate = part["target_high_risk"].mean()

    persist = alert_budget_metrics(part, "is_high_risk_now", cap)
    n_base = persist["flagged"]
    rows.append(
        {
            "split": split_name,
            "model": "persistence",
            "volume_x": 1,
            "alerts_per_hour": n_base / hours,
            "precision": persist["precision_at_k"],
            "recall": persist["recall_at_k"],
            "lift_vs_random": persist["precision_at_k"] / base_rate,
        }
    )

    for mult in [1, 2, 4, 8]:
        chosen = top_n_with_cap(part, "lgbm", n_base * mult, cap)
        hits = int(chosen["target_high_risk"].sum())
        precision = hits / len(chosen)
        rows.append(
            {
                "split": split_name,
                "model": "lightgbm",
                "volume_x": mult,
                "alerts_per_hour": len(chosen) / hours,
                "precision": precision,
                "recall": hits / positives,
                "lift_vs_random": precision / base_rate,
            }
        )

table = pd.DataFrame(rows).round(3)
print(table.to_string(index=False))
table.to_csv(out_dir / "matched_volume.csv", index=False)
