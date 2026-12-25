-- Winter only (November to January). Wind and smog both follow the seasons, so using the
-- whole year would mostly compare summer with winter.
select
    city_id,
    case
        when wind_speed_avg_kmh < 5 then '1: under 5 km/h'
        when wind_speed_avg_kmh < 8 then '2: 5 to 8 km/h'
        when wind_speed_avg_kmh < 11 then '3: 8 to 11 km/h'
        else '4: 11 km/h and over'
    end as wind_band,
    count(*) as days,
    avg(pm2_5_avg) as pm2_5_avg
from {{ ref('fct_air_quality_daily') }}
where month(date_local) in (11, 12, 1)
    and wind_speed_avg_kmh is not null
group by all
