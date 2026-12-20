import pandas as pd

from ride_risk.components.evaluator import alert_budget_metrics
from ride_risk.utils import load_config, project_root

config = load_config()
test_start = pd.Timestamp(config["split"]["test_start"])
out_dir = project_root() / config["paths"]["artifacts_dir"]
df = pd.read_parquet(out_dir / "predictions.parquet")
df["hybrid"] = df["is_high_risk_now"].astype(float) + df["lgbm"]

parts = {
    "val": df[df["hour_ts"] < test_start],
    "test": df[df["hour_ts"] >= test_start],
}
models = {"lightgbm": "lgbm", "hybrid": "hybrid"}

rows = []
for split_name, part in parts.items():
    hours = part["hour_ts"].nunique()
    base_rate = part["target_high_risk"].mean()

    for model_name, col in models.items():
        for k in [1, 2, 3, 4, 5, 8, 10, 15, 20]:
            m = alert_budget_metrics(part, col, k)
            rows.append(
                {
                    "split": split_name,
                    "model": model_name,
                    "k": k,
                    "alerts_per_hour": m["flagged"] / hours,
                    "precision": m["precision_at_k"],
                    "recall": m["recall_at_k"],
                    "lift_vs_random": m["precision_at_k"] / base_rate,
                }
            )

    m = alert_budget_metrics(part, "is_high_risk_now", 15)
    rows.append(
        {
            "split": split_name,
            "model": "persistence",
            "k": 15,
            "alerts_per_hour": m["flagged"] / hours,
            "precision": m["precision_at_k"],
            "recall": m["recall_at_k"],
            "lift_vs_random": m["precision_at_k"] / base_rate,
        }
    )

table = pd.DataFrame(rows).round(3)
print(table.to_string(index=False))
table.to_csv(out_dir / "alert_curve.csv", index=False)
