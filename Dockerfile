FROM apache/airflow:3.4.1-python3.12

# dbt gets its own environment, because its dependencies clash with Airflow's.
USER root
RUN mkdir -p /opt/airq/data /opt/dbt && chown -R airflow:0 /opt/airq /opt/dbt
USER airflow

RUN python -m venv /opt/dbt && /opt/dbt/bin/pip install --no-cache-dir \
    "dbt-core==1.12.*" "dbt-duckdb==1.12.*"

COPY --chown=airflow:0 . /opt/airq

ENV AIRQ_HOME=/opt/airq \
    AIRQ_DATA_DIR=/opt/airq/data \
    AIRQ_DBT_BIN=/opt/dbt/bin/dbt \
    PYTHONPATH=/opt/airq/src:/opt/airq/dags \
    DBT_SEND_ANONYMOUS_USAGE_STATS=false \
    AIRFLOW__CORE__DAGS_FOLDER=/opt/airq/dags \
    AIRFLOW__CORE__LOAD_EXAMPLES=False \
    AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=False
