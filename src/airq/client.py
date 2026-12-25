"""Small Open-Meteo client: one request for many cities, with retries."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import date

import requests

from airq.config import City, Source

log = logging.getLogger(__name__)

RETRY_STATUSES = {429, 500, 502, 503, 504}
# Open-Meteo's free limits reset every minute, so a 429 waits for a new window.
RATE_LIMIT_WAIT = 61


class ApiError(RuntimeError):
    """The API refused the request or kept failing."""


def fetch(
    source: Source,
    cities: list[City],
    start: date,
    end: date,
    *,
    session: requests.Session | None = None,
    attempts: int = 5,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict]:
    """Return one JSON payload per city, in the same order as ``cities``."""
    session = session or requests.Session()
    params = {
        "latitude": ",".join(str(c.latitude) for c in cities),
        "longitude": ",".join(str(c.longitude) for c in cities),
        "hourly": ",".join(source.variables),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "timezone": "GMT",
    }
    problem = ""
    for attempt in range(1, attempts + 1):
        wait = 2.0**attempt
        try:
            response = session.get(source.url, params=params, timeout=90)
        except (requests.ConnectionError, requests.Timeout) as exc:
            problem = type(exc).__name__
        else:
            if response.ok:
                payload = response.json()
                payloads = payload if isinstance(payload, list) else [payload]
                if len(payloads) != len(cities):
                    raise ApiError(
                        f"{source.name}: asked for {len(cities)} cities, got {len(payloads)}"
                    )
                return payloads
            problem = f"HTTP {response.status_code}: {response.text[:200]}"
            if response.status_code not in RETRY_STATUSES:
                raise ApiError(f"{source.name}: {problem}")
            if response.status_code == 429:
                wait = RATE_LIMIT_WAIT
        if attempt < attempts:
            log.warning("%s attempt %d failed (%s), retrying", source.name, attempt, problem)
            sleep(wait)
    raise ApiError(f"{source.name}: gave up after {attempts} attempts ({problem})")
