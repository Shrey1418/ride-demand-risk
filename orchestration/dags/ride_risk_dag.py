from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PROJECT = "/opt/project"
PY = "/opt/ride_venv/bin/python"
DBT = "/opt/ride_venv/bin/dbt"

with DAG(
    dag_id="ride_demand_risk",
    start_date=datetime(2024, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=2)},
) as dag:

    def step(task_id: str, command: str, cwd: str = PROJECT) -> BashOperator:
        return BashOperator(task_id=task_id, bash_command=command, cwd=cwd)

    download = step("download", f"{PY} -m ride_risk.components.downloader")
    validate = step("validate", f"{PY} -m ride_risk.components.validator")
    dbt_build = step(
        "dbt_build",
                f"{DBT} build --profiles-dir {PROJECT}/orchestration --target-path /tmp/dbt_target --log-path /tmp/dbt_logs",
        cwd=f"{PROJECT}/dbt",
    )
    train = step("train", f"{PY} scripts/train_lgbm.py")
    alert_curve = step("alert_curve", f"{PY} scripts/alert_curve.py")
    matched_volume = step("matched_volume", f"{PY} scripts/matched_volume.py")
    export = step("export_app_data", f"{PY} scripts/export_app_data.py")

    download >> validate >> dbt_build >> train >> alert_curve >> matched_volume >> export