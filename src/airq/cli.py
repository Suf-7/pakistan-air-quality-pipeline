"""Command line entry point, used for local runs and backfills without Airflow."""

from __future__ import annotations

import argparse
import logging
from datetime import UTC, date, datetime, timedelta

from airq.config import FIRST_DATE, SOURCES
from airq.landing import extract_window, windows


def main(argv: list[str] | None = None) -> None:
    today = datetime.now(UTC).date()
    parser = argparse.ArgumentParser(prog="airq", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    extract = sub.add_parser("extract", help="land a date range as Parquet")
    extract.add_argument("--start", type=date.fromisoformat, default=today - timedelta(days=7))
    extract.add_argument("--end", type=date.fromisoformat, default=today - timedelta(days=1))
    extract.add_argument("--full", action="store_true", help=f"start from {FIRST_DATE}")
    extract.add_argument("--source", choices=sorted(SOURCES), action="append")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    start = FIRST_DATE if args.full else args.start
    for name in args.source or SOURCES:
        for window in windows(start, args.end):
            extract_window(SOURCES[name], *window)


if __name__ == "__main__":
    main()
