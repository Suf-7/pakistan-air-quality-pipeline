-- A left join, so an hour still counts when its weather is missing. The weather columns
-- fill in on a later run, once that hour has been extracted.
select
    a.city_id,
    a.observed_at_utc,
    a.observed_at_utc + interval 5 hour as observed_at_local, -- Pakistan has no daylight saving
    a.pm2_5,
    a.pm10,
    a.nitrogen_dioxide,
    a.sulphur_dioxide,
    a.ozone,
    a.carbon_monoxide,
    w.temperature_c,
    w.humidity_pct,
    w.wind_speed_kmh,
    w.precipitation_mm,
    w.pressure_hpa,
    greatest(a.extracted_at_utc, coalesce(w.extracted_at_utc, a.extracted_at_utc)) as extracted_at_utc
from {{ ref('stg_air_quality') }} as a
left join {{ ref('stg_weather') }} as w
    on a.city_id = w.city_id
    and a.observed_at_utc = w.observed_at_utc
where a.observed_at_utc not in (select observed_at_utc from {{ ref('int_faulty_hours') }})
