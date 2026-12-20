import pandas as pd
from sklearn.metrics import average_precision_score

from ride_risk.components.dataset import FEATURES, load_frame
from ride_risk.components.evaluator import alert_budget_metrics
from ride_risk.components.splitter import time_split
from ride_risk.components.trainer import train_lgbm
from ride_risk.utils import load_config

config = load_config()
split = config["split"]
lead = config["modeling"]["lead_hours"]

df = load_frame()
train, val, test = time_split(df, split["val_start"], split["test_start"], split["end"], lead)

variants = {
    "full": FEATURES,
    "without zone_id": [f for f in FEATURES if f != "zone_id"],
}

rows = []
for variant, feats in variants.items():
    model = train_lgbm(train, val, feats)
    for split_name, part in [("val", val), ("test", test)]:
        part = part.copy()
        part["score"] = model.predict_proba(part[feats])[:, 1]
        y = part["target_high_risk"].astype(int)
        m4 = alert_budget_metrics(part, "score", 4)
        m15 = alert_budget_metrics(part, "score", 15)
        rows.append(
            {
                "variant": variant,
                "split": split_name,
                "trees": model.best_iteration_,
                "pr_auc": average_precision_score(y, part["score"]),
                "precision_at_4": m4["precision_at_k"],
                "recall_at_4": m4["recall_at_k"],
                "precision_at_15": m15["precision_at_k"],
                "recall_at_15": m15["recall_at_k"],
            }
        )

print(pd.DataFrame(rows).round(4).to_string(index=False))
