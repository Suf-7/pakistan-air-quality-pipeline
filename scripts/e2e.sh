#!/usr/bin/env bash
# Trigger a short backfill in the running container and wait for the transform DAG.
set -euo pipefail

af() { docker compose exec -T airflow airflow "$@"; }

for _ in $(seq 30); do
    af dags list -o plain 2>/dev/null | grep -q airq_backfill && break
    sleep 5
done

af dags trigger airq_backfill --conf '{"start": "2025-11-01", "end": "2025-11-10"}' >/dev/null

for _ in $(seq 60); do
    runs=$(af dags list-runs airq_transform -o plain 2>/dev/null || true)
    if grep -qw success <<<"$runs"; then
        echo "airq_transform succeeded"
        exit 0
    fi
    if grep -qw failed <<<"$runs"; then
        break
    fi
    sleep 5
done
echo "airq_transform did not succeed:"
echo "${runs:-no runs}"
exit 1
