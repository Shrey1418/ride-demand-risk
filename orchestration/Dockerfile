FROM apache/airflow:3.4.1-python3.13

USER root
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
RUN mkdir /opt/ride_venv && chown airflow /opt/ride_venv

USER airflow
RUN python -m venv /opt/ride_venv
COPY requirements.txt /tmp/requirements.txt
RUN --mount=type=cache,target=/tmp/pipcache,uid=50000 PIP_USER=false /opt/ride_venv/bin/pip install --cache-dir /tmp/pipcache --retries 10 --timeout 120 -r /tmp/requirements.txt
ENV PYTHONPATH=/opt/project/src
ENV MLFLOW_DB_FILE=mlflow_airflow.db