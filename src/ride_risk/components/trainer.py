import lightgbm as lgb
import pandas as pd

DEFAULT_PARAMS = {
    "objective": "binary",
    "metric": "average_precision",
    "n_estimators": 2000,
    "learning_rate": 0.03,
    "num_leaves": 31,
    "min_child_samples": 200,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "reg_lambda": 1.0,
    "n_jobs": -1,
    "random_state": 42,
    "verbose": -1,
}


def train_lgbm(
    train: pd.DataFrame,
    val: pd.DataFrame,
    features: list[str],
    params: dict | None = None,
    patience: int = 100,
) -> lgb.LGBMClassifier:
    model = lgb.LGBMClassifier(**(params or DEFAULT_PARAMS))
    model.fit(
        train[features],
        train["target_high_risk"].astype(int),
        eval_X=val[features],
        eval_y=val["target_high_risk"].astype(int),
        callbacks=[lgb.early_stopping(patience, verbose=False)],
    )
    return model
