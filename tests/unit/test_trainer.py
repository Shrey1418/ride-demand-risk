import numpy as np
import pandas as pd

from ride_risk.components.trainer import DEFAULT_PARAMS, train_lgbm


def test_trainer_learns_a_simple_signal():
    rng = np.random.default_rng(0)
    n = 4000
    x = rng.normal(size=n)
    noise = rng.normal(size=n)
    df = pd.DataFrame({"f1": x, "f2": noise})
    df["target_high_risk"] = (x + 0.5 * rng.normal(size=n) > 1.0).astype(int)

    train, val = df.iloc[:3000], df.iloc[3000:]
    params = {**DEFAULT_PARAMS, "n_estimators": 100, "min_child_samples": 20}
    model = train_lgbm(train, val, ["f1", "f2"], params=params)

    scores = model.predict_proba(val[["f1", "f2"]])[:, 1]
    positives = scores[val["target_high_risk"].to_numpy() == 1]
    negatives = scores[val["target_high_risk"].to_numpy() == 0]
    assert positives.mean() > negatives.mean()
