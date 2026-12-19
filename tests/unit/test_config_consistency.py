import yaml

from ride_risk.utils import load_config, project_root


def test_dbt_vars_match_config():
    config = load_config()
    path = project_root() / "dbt" / "dbt_project.yml"
    with open(path, encoding="utf-8") as f:
        dbt_vars = yaml.safe_load(f)["vars"]

    modeling = config["modeling"]
    label = config["label"]
    assert dbt_vars["baseline_weeks"] == modeling["baseline_weeks"]
    assert dbt_vars["lead_hours"] == modeling["lead_hours"]
    assert dbt_vars["min_requests"] == modeling["min_requests"]
    assert dbt_vars["min_valid_wait_trips"] == label["min_valid_wait_trips"]
    assert dbt_vars["surge_sd"] == label["surge_sd"]
    assert dbt_vars["wait_ratio"] == label["wait_ratio"]
