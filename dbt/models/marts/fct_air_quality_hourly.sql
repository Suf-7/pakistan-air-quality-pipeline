{{ config(
    materialized='incremental',
    unique_key=['city_id', 'observed_at_utc'],
    incremental_strategy='delete+insert',
    on_schema_change='fail'
) }}

select
    h.city_id,
    h.observed_at_utc,
    h.observed_at_local,
    cast(h.observed_at_local as date) as date_local,
    h.pm2_5,
    h.pm10,
    h.nitrogen_dioxide,
    h.sulphur_dioxide,
    h.ozone,
    h.carbon_monoxide,
    h.temperature_c,
    h.humidity_pct,
    h.wind_speed_kmh,
    h.precipitation_mm,
    h.pressure_hpa,
    h.extracted_at_utc
from {{ ref('int_hourly_joined') }} as h
{% if is_incremental() %}
-- Compare each row with the stored version instead of one global high-water mark. A slow
-- backfill can land rows that were extracted before the latest daily run, and a single
-- mark would skip them for good.
left join {{ this }} as stored
    on h.city_id = stored.city_id
    and h.observed_at_utc = stored.observed_at_utc
where stored.extracted_at_utc is null
    or h.extracted_at_utc > stored.extracted_at_utc
{% endif %}
