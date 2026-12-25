-- Gaps and islands: consecutive smog days share the same (date - row number).
with smog_days as (
    select
        city_id,
        date_local,
        pm2_5_avg,
        aqi,
        date_local - cast(row_number() over (partition by city_id order by date_local) as integer) as island
    from {{ ref('fct_air_quality_daily') }}
    where aqi >= {{ var('smog_aqi') }}
)

select
    city_id,
    min(date_local) as started_on,
    max(date_local) as ended_on,
    count(*) as days,
    avg(pm2_5_avg) as pm2_5_avg,
    max(aqi) as peak_aqi,
    arg_max(date_local, aqi) as peak_on
from smog_days
group by city_id, island
having count(*) >= {{ var('smog_min_days') }}
