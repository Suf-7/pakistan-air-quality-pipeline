-- Hours when the upstream model itself was broken. From 13 to 15 December 2022 every city
-- drops to about 0.7 µg/m³ of PM2.5 with exactly zero NO2, then jumps back. NO2 is never
-- zero in ten cities at once, so that is the signature used here.
select
    observed_at_utc,
    count(*) as cities,
    max(pm2_5) as pm2_5_max
from {{ ref('stg_air_quality') }}
group by observed_at_utc
having count(*) >= 5
    and max(nitrogen_dioxide) = 0
