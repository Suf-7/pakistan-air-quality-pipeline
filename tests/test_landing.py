from datetime import date, datetime

import pyarrow.parquet as pq
import pytest

from airq import client, landing
from airq.config import AIR_QUALITY, SOURCES, WEATHER, City, load_cities

CITY = City("lahore", 31.5, 74.3)
NOW = datetime(2026, 1, 1)


def payload(source, hours=3, **overrides):
    hourly = {"time": [f"2025-11-01T{h:02d}:00" for h in range(hours)]}
    hourly |= {v: [1.5] * hours for v in source.variables}
    return {"hourly": hourly | overrides}


def test_city_seed_is_valid():
    cities = load_cities()
    assert len({c.city_id for c in cities}) == len(cities) == 10
    assert all(23 < c.latitude < 37 and 60 < c.longitude < 78 for c in cities)


@pytest.mark.parametrize("source", SOURCES.values(), ids=SOURCES)
def test_table_has_the_contract_schema(source):
    table = landing.to_table(source, [CITY], [payload(source)], NOW)
    assert table.schema == landing.schema(source)
    assert table.num_rows == 3


def test_nulls_and_integers_are_accepted():
    p = payload(AIR_QUALITY, pm2_5=[None, 7, 8.5])
    table = landing.to_table(AIR_QUALITY, [CITY], [p], NOW)
    assert table["pm2_5"].to_pylist() == [None, 7.0, 8.5]


@pytest.mark.parametrize("bad", [{"pm2_5": [1.0]}, {"time": []}])
def test_uneven_or_empty_payload_is_rejected(bad):
    with pytest.raises(landing.ContractError):
        landing.to_table(AIR_QUALITY, [CITY], [payload(AIR_QUALITY, **bad)], NOW)


def test_missing_column_is_named():
    p = payload(WEATHER)
    del p["hourly"]["wind_speed_10m"]
    with pytest.raises(landing.ContractError, match="wind_speed_10m"):
        landing.to_table(WEATHER, [CITY], [p], NOW)


def test_rerunning_a_window_replaces_the_file(tmp_path, monkeypatch):
    monkeypatch.setenv("AIRQ_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(
        client, "fetch", lambda source, cities, *_: [payload(source) for _ in cities]
    )
    day = date(2025, 11, 1)
    first = landing.extract_window(AIR_QUALITY, day, day)
    second = landing.extract_window(AIR_QUALITY, day, day)
    assert first == second
    assert [p.name for p in first.parent.iterdir()] == ["2025-11-01_2025-11-01.parquet"]
    assert pq.read_metadata(first).num_rows == 30


def test_windows_cover_the_range_once():
    got = list(landing.windows(date(2025, 1, 1), date(2025, 1, 10), days=4))
    assert got == [
        (date(2025, 1, 1), date(2025, 1, 4)),
        (date(2025, 1, 5), date(2025, 1, 8)),
        (date(2025, 1, 9), date(2025, 1, 10)),
    ]
    with pytest.raises(ValueError):
        list(landing.windows(date(2025, 1, 2), date(2025, 1, 1)))
