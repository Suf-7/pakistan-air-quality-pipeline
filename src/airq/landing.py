"""Turn API payloads into typed Parquet files in the landing zone.

Each file holds one source and one date window. The file name comes from the window,
so running the same window again replaces the file instead of adding a second copy.
Windows may overlap: dbt keeps the row that was extracted last.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from airq import client
from airq.config import City, Source, data_dir, load_cities

log = logging.getLogger(__name__)


class ContractError(ValueError):
    """The API response does not have the shape the pipeline expects."""


def schema(source: Source) -> pa.Schema:
    return pa.schema(
        [
            pa.field("city_id", pa.string(), nullable=False),
            pa.field("observed_at_utc", pa.timestamp("us"), nullable=False),
            *[pa.field(v, pa.float64()) for v in source.variables],
            pa.field("extracted_at_utc", pa.timestamp("us"), nullable=False),
        ]
    )


def to_table(
    source: Source, cities: list[City], payloads: list[dict], extracted_at: datetime
) -> pa.Table:
    """Flatten the column-oriented JSON, failing loudly if the contract is broken."""
    tables = []
    for city, payload in zip(cities, payloads, strict=True):
        hourly = payload.get("hourly") or {}
        missing = [c for c in ("time", *source.variables) if c not in hourly]
        if missing:
            raise ContractError(f"{source.name}/{city.city_id}: missing {', '.join(missing)}")
        n = len(hourly["time"])
        uneven = [v for v in source.variables if len(hourly[v]) != n]
        if n == 0 or uneven:
            raise ContractError(f"{source.name}/{city.city_id}: empty or uneven columns {uneven}")
        columns = {
            "city_id": [city.city_id] * n,
            "observed_at_utc": [datetime.fromisoformat(t) for t in hourly["time"]],
            **{v: [None if x is None else float(x) for x in hourly[v]] for v in source.variables},
            "extracted_at_utc": [extracted_at] * n,
        }
        tables.append(pa.table(columns, schema=schema(source)))
    return pa.concat_tables(tables)


def landing_path(source: Source, start: date, end: date) -> Path:
    return data_dir() / "landing" / source.name / f"{start.isoformat()}_{end.isoformat()}.parquet"


def extract_window(source: Source, start: date, end: date) -> Path:
    """Fetch one window for every city and write it atomically."""
    cities = load_cities()
    payloads = client.fetch(source, cities, start, end)
    now = datetime.now(UTC).replace(tzinfo=None)
    table = to_table(source, cities, payloads, now)

    path = landing_path(source, start, end)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    pq.write_table(table, tmp, compression="zstd")
    os.replace(tmp, path)
    log.info("%s: %d rows to %s", source.name, table.num_rows, path.name)
    return path


def windows(start: date, end: date, days: int = 90) -> Iterator[tuple[date, date]]:
    """Split an inclusive date range into windows of at most ``days`` days."""
    if start > end:
        raise ValueError(f"start {start} is after end {end}")
    while start <= end:
        stop = min(start + timedelta(days=days - 1), end)
        yield start, stop
        start = stop + timedelta(days=1)
