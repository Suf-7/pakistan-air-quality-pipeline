"""Paths, cities and source definitions shared by the CLI, the DAGs and the tests."""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(os.environ.get("AIRQ_HOME", Path(__file__).resolve().parents[2]))
# The city list is a dbt seed, so Python and SQL read the same file.
CITIES_FILE = PROJECT_ROOT / "dbt" / "seeds" / "cities.csv"

# First full day of data in Open-Meteo's global air quality archive for these cities.
FIRST_DATE = date(2022, 8, 4)


def data_dir() -> Path:
    return Path(os.environ.get("AIRQ_DATA_DIR", PROJECT_ROOT / "data"))


@dataclass(frozen=True)
class City:
    city_id: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    variables: tuple[str, ...]


AIR_QUALITY = Source(
    name="air_quality",
    url="https://air-quality-api.open-meteo.com/v1/air-quality",
    variables=(
        "pm2_5",
        "pm10",
        "nitrogen_dioxide",
        "sulphur_dioxide",
        "ozone",
        "carbon_monoxide",
    ),
)

WEATHER = Source(
    name="weather",
    url="https://archive-api.open-meteo.com/v1/archive",
    variables=(
        "temperature_2m",
        "relative_humidity_2m",
        "wind_speed_10m",
        "precipitation",
        "surface_pressure",
    ),
)

SOURCES = {s.name: s for s in (AIR_QUALITY, WEATHER)}


def load_cities(path: Path | None = None) -> list[City]:
    with open(path or CITIES_FILE, encoding="utf-8", newline="") as f:
        return [
            City(r["city_id"], float(r["latitude"]), float(r["longitude"]))
            for r in csv.DictReader(f)
        ]
