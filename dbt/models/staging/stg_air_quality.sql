select
    city_id,
    observed_at_utc,
    pm2_5,
    pm10,
    nitrogen_dioxide,
    sulphur_dioxide,
    ozone,
    carbon_monoxide,
    extracted_at_utc
from {{ source('landing', 'air_quality') }}
where pm2_5 is not null
{{ latest_per_hour() }}
