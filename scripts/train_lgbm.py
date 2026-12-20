import json

import pandas as pd

from ride_risk.components.dataset import FEATURES, load_frame
from ride_risk.components.evaluator import evaluate_scores
from ride_risk.components.splitter import time_split
from ride_risk.components.trainer import DEFAULT_PARAMS, train_lgbm
from ride_risk.tracking import log_run
from ride_risk.utils import load_config, project_root

config = load_config()
split = config["split"]
k = config["modeling"]["alert_budget"]
lead = config["modeling"]["lead_hours"]

df = load_frame()
train, val, test = time_split(df, split["val_start"], split["test_start"], split["end"], lead)
print(f"rows -> train: {len(train)}, val: {len(val)}, test: {len(test)}")

model = train_lgbm(train, val, FEATURES)
print(f"best iteration: {model.best_iteration_}")

val = val.copy()
test = test.copy()
val["lgbm"] = model.predict_proba(val[FEATURES])[:, 1]
test["lgbm"] = model.predict_proba(test[FEATURES])[:, 1]

rows = []
for split_name, part in [("val", val), ("test", test)]:
    for model_name, col in [("persistence", "is_high_risk_now"), ("lightgbm", "lgbm")]:
        result = evaluate_scores(part, col, k)
        result.update({"split": split_name, "model": model_name})
        rows.append(result)

order = ["split", "model", "rows", "base_rate_pct", "pr_auc", "flagged",
         "precision_at_k", "recall_at_k"]
print(pd.DataFrame(rows)[order].round(4).to_string(index=False))

importance = pd.Series(
    model.booster_.feature_importance(importance_type="gain"), index=FEATURES
).sort_values(ascending=False)
print("\ntop 12 features by gain share (%)")
print((100 * importance / importance.sum()).head(12).round(1).to_string())

out_dir = project_root() / config["paths"]["artifacts_dir"]
out_dir.mkdir(parents=True, exist_ok=True)
(out_dir / "lgbm_metrics.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
model.booster_.save_model((out_dir / "lgbm_model.txt").as_posix())
keep = ["hour_ts", "zone_id", "target_high_risk", "is_high_risk_now", "lgbm"]
pd.concat([val[keep], test[keep]]).to_parquet(out_dir / "predictions.parquet", index=False)

metrics = {}
for row in rows:
    for key in ["base_rate_pct", "pr_auc", "precision_at_k", "recall_at_k"]:
        metrics[f"{row['split']}_{row['model']}_{key}"] = float(row[key])

run_id = log_run(
    run_name="lightgbm_full",
    params={
        **DEFAULT_PARAMS,
        "best_iteration": model.best_iteration_,
        "n_features": len(FEATURES),
        "train_rows": len(train),
    },
    metrics=metrics,
    artifact_paths=[out_dir / "lgbm_metrics.json", out_dir / "lgbm_model.txt"],
)
print(f"saved metrics, model and predictions to artifacts/. MLflow run id: {run_id}")
