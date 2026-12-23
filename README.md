# Ride-Hailing Demand-Risk Pipeline (NYC)

Flags which NYC taxi zones are likely to face high demand **and** long pickup waits 2 hours from now.

**Live app:** https://ride-demand-risk-bbkiyyv2s3fbqvaedufarq.streamlit.app/

![Forecast view](docs/images/app_1.png)

![Map and alert list](docs/images/app_2.png)

*Example of a busy hour: 15 alerts caught 9 of 58 stressed zones. A typical test hour is 0.6 of 2.8.*

## Problem
Operations teams can act on only a limited number of zones each hour. This project ranks
zones by risk so that a fixed alert budget goes to the most useful places.

A zone-hour is **high risk** when demand is at least 1.5 standard deviations above its usual
level for that hour of the week, and the 90th percentile wait is at least 1.3 times usual.

## Pipeline

```mermaid
flowchart LR
  A[NYC TLC Parquet] --> B[Validate] --> C[dbt + DuckDB] --> D[LightGBM] --> E[Streamlit app]
```

- Data: about 200 million NYC high-volume for-hire trips, November 2023 to August 2024
- 1.9 million zone-hour rows built with dbt, with data tests including leakage checks
- Time-based split: train to May 2024, validate on June, test on July and August
- Experiment tracking with MLflow, CI with GitHub Actions, orchestration with Airflow

## Tech stack

| Layer | Tools |
|---|---|
| Language | Python, SQL |
| Data processing and modelling layers | DuckDB, dbt, pandas |
| Machine learning | LightGBM, scikit-learn |
| Experiment tracking | MLflow |
| App | Streamlit, Plotly |
| Orchestration | Apache Airflow, Docker |
| Testing and CI | pytest, dbt tests, Ruff, GitHub Actions |


## Results
The baseline is **persistence**: if a zone is high risk now, assume it will be in 2 hours.

Same number of alerts for both:

| Period | Alerts per hour | Persistence precision / recall | LightGBM precision / recall |
|---|---|---|---|
| Validation | 3.8 | 10.9% / 8.5% | 12.2% / 9.5% |
| Test | 1.7 | 11.7% / 7.1% | 13.6% / 8.2% |

- Test PR-AUC: 0.065 for LightGBM, 0.035 for persistence (base rate 1.07%)
- At 15 alerts per hour, LightGBM reaches 20% recall on test, with 3.8% precision
- Persistence flags only zones already at risk, so it cannot use a larger budget

## Limitations
- The gain over persistence at equal volume is modest
- Most alerts are false positives, because the event is rare
- The risk label is a rule I defined, not an observed ground truth
- There is no driver supply data, and unfulfilled requests are missing
- The app replays historical predictions; it is not a real-time service

## Run it locally (Windows)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
python -m ride_risk.components.downloader   # about 4.5 GB
python -m ride_risk.components.validator
Copy-Item dbt\profiles.yml.example dbt\profiles.yml
cd dbt; dbt build --profiles-dir .; cd ..
python scripts\train_lgbm.py
python scripts\alert_curve.py
python scripts\matched_volume.py
python scripts\export_app_data.py
streamlit run app\streamlit_app.py
```

## Run with Airflow

Needs Docker with about 10 GB of memory. This setup is for local development only.

```powershell
docker compose -f orchestration\docker-compose.yml up -d --build
```

Open http://localhost:8080 and trigger `ride_demand_risk`.

![Airflow run](docs/images/airflow_run.png)

## Design decisions
- [Data quality rules](docs/decisions/0001-data-quality-rules.md)
- [Risk label definition](docs/decisions/0002-risk-label-definition.md)
- [How models are compared](docs/decisions/0003-model-comparison.md)
