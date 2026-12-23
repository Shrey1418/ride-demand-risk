import os

import mlflow

from ride_risk.utils import project_root


def log_run(
    run_name: str,
    params: dict,
    metrics: dict,
    artifact_paths: list,
    experiment: str = "ride-demand-risk",
) -> str:
    db_path = (project_root() / os.getenv("MLFLOW_DB_FILE", "mlflow.db")).as_posix()
    mlflow.set_tracking_uri(f"sqlite:///{db_path}")
    mlflow.set_experiment(experiment)
    with mlflow.start_run(run_name=run_name) as run:
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        for path in artifact_paths:
            mlflow.log_artifact(str(path))
        return run.info.run_id
