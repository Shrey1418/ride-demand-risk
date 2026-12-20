import json

import duckdb
import pandas as pd

from ride_risk.components.evaluator import evaluate_scores
from ride_risk.components.splitter import time_split
from ride_risk.utils import load_config, project_root

config = load_config()
split = config["split"]
k = config["modeling"]["alert_budget"]
lead = config["modeling"]["lead_hours"]
db_path = (project_root() / config["paths"]["duckdb_path"]).as_posix()

BASELINES = {
    "persistence (risk now)": "is_high_risk_now",
    "same hour last week": "target_risk_last_week",
    "trailing prior-weeks rate": "target_risk_rate_prior_weeks",
}

con = duckdb.connect(db_path, read_only=True)
df = con.execute(
    """
    SELECT hour_ts, zone_id, target_high_risk, is_high_risk_now,
           target_risk_last_week, target_risk_rate_prior_weeks
    FROM fct_zone_hour
    WHERE target_high_risk IS NOT NULL
    """
).df()
df = df.dropna(subset=list(BASELINES.values()))

train, val, test = time_split(df, split["val_start"], split["test_start"], split["end"], lead)
print(f"rows -> train: {len(train)}, val: {len(val)}, test: {len(test)}")

rows = []
for split_name, part in [("val", val), ("test", test)]:
    for model_name, col in BASELINES.items():
        result = evaluate_scores(part, col, k)
        result.update({"split": split_name, "model": model_name})
        rows.append(result)

order = ["split", "model", "rows", "base_rate_pct", "pr_auc", "flagged",
         "precision_at_k", "recall_at_k"]
print(pd.DataFrame(rows)[order].round(4).to_string(index=False))

out_dir = project_root() / config["paths"]["artifacts_dir"]
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / "baselines.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
