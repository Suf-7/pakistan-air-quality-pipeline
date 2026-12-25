select
    city_id,
    observed_at_utc,
    temperature_2m as temperature_c,
    relative_humidity_2m as humidity_pct,
    wind_speed_10m as wind_speed_kmh,
    precipitation as precipitation_mm,
    surface_pressure as pressure_hpa,
    extracted_at_utc
from {{ source('landing', 'weather') }}
where temperature_2m is not null
{{ latest_per_hour() }}
