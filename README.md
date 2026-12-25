# Pakistan Air Quality Pipeline

[![CI](https://github.com/Suf-7/pakistan-air-quality-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/Suf-7/pakistan-air-quality-pipeline/actions/workflows/ci.yml)

A daily data pipeline that tracks smog in ten Pakistani cities. **Airflow** pulls hourly air quality and weather data into Parquet, **dbt** turns it into tested tables in **DuckDB**, and a **Streamlit** dashboard shows the result. It covers August 2022 to today: about 384,000 city-hours.

It needs no API keys and no cloud account.

![Dashboard showing monthly PM2.5 by city, the daily trend in Lahore, the effect of wind and the longest smog episodes](docs/images/dashboard.png)

## What the data shows

Figures cover 4 August 2022 to 24 December 2026.

- **Every day is a bad day in Punjab.** Lahore was above the WHO daily guideline for PM2.5 (15 µg/m³) on 99.9% of days, and Faisalabad on all of them.
- **Faisalabad is worse than Lahore**, with a mean of 77 µg/m³ against 72.
- **Lahore's winters are not improving.** The November to January mean was 123, 114, 123 and 125 µg/m³ over the last four full winters.
- **Still air goes with smog.** On winter days with wind under 5 km/h, Lahore averages 140 µg/m³. Between 5 and 8 km/h it averages 105. This is a correlation, not proof of cause.

> **These are model values, not sensor readings.** They come from the CAMS global model, which has a grid of roughly 45 km. That suits comparing cities and seasons. It can miss local peaks, so don't use it for health decisions.

## How it works

![Architecture: Open-Meteo APIs to Parquet landing zone to DuckDB with dbt to dashboard, run by Airflow](docs/images/architecture.png)

| Step | What happens |
|---|---|
| **Extract** | One request covers all ten cities. Responses are checked against a fixed schema, and timeouts and rate limits are retried. |
| **Land** | Each source and date window becomes one Parquet file. Running a window again replaces its file. |
| **Staging** | Windows overlap, so only the newest extract of each city and hour is kept. |
| **Marts** | An incremental hourly fact table, daily means with the US EPA air quality index, and smog episodes. |
| **Test** | 25 data tests run with every build. If one fails, nothing downstream of it is built. |

### The DAGs

![Airflow showing the backfill, daily extract and transform DAGs, all successful](docs/images/airflow-dags.png)

- `airq_extract_daily` lands the last seven days every morning at 07:00 Pakistan time.
- `airq_backfill` loads any date range. Each 90-day window is its own mapped task, so one failure can be retried alone. The full history takes about a minute.
- `airq_transform` runs dbt whenever either of them lands new files, through an Airflow asset.

## Design decisions

**Incremental loads compare rows, not a high-water mark.** The common pattern is "take everything newer than the latest row". A slow backfill can land rows that were extracted *before* the latest daily run, and that pattern would skip them for good. Here each row is compared with its stored version, and a unit test covers this case.

**One DAG writes to the warehouse.** DuckDB allows a single writer. The extract DAGs only write files, so a backfill and a daily run can overlap safely.

**dbt has its own environment.** Its dependencies clash with Airflow's, so Airflow calls it as a command.

**Two problems in the source data, both now covered by tests:**

1. *Rawalpindi and Islamabad had identical values*, because they share one grid cell of the model. I replaced Rawalpindi with Sukkur, and a test now fails if any two cities match exactly.
2. *For 60 hours in December 2022 every city dropped to almost zero*, then jumped back. That was a fault in the source. `int_faulty_hours` finds these hours and leaves them out, and a test fails if the list grows.

## Run it

### With Docker

```bash
git clone https://github.com/Suf-7/pakistan-air-quality-pipeline.git
cd pakistan-air-quality-pipeline
docker compose up --build
```

Open http://localhost:8080 and trigger `airq_backfill`. The transform starts by itself afterwards.

### Without Airflow

Works on Windows, macOS and Linux with Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dbt,dashboard,dev]"

airq extract --full                  # download the history
cd dbt
dbt build --exclude-resource-type unit_test
cd ..
streamlit run dashboard/app.py
```

To try it offline, set `AIRQ_DATA_DIR` to the full path of `sample_data` and skip the extract. It holds 40 days of real data.

## Tests

```bash
pytest                               # extract, landing files and DAGs
cd dbt
dbt test --select test_type:unit     # SQL logic; run dbt build once first
```

CI runs these on every push, checks that a second dbt run changes 0 rows, then builds the Docker image and runs the pipeline end to end in Airflow against the live API.

## Project layout

```
src/airq/        extract and load: API client, schema checks, Parquet files, CLI
dags/            the three Airflow DAGs
dbt/             models, seeds, macros, data tests and unit tests
dashboard/       Streamlit app
sample_data/     40 days of real data for CI and offline use
tests/           Python tests
```

## Data and licence

Data: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0), based on the [Copernicus Atmosphere Monitoring Service](https://atmosphere.copernicus.eu/) and weather reanalysis. The free API is for non-commercial use.

Code: [MIT](LICENSE).
