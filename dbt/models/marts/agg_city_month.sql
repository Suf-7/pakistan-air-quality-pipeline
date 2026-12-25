select
    city_id,
    cast(date_trunc('month', date_local) as date) as month,
    count(*) as days_observed,
    avg(pm2_5_avg) as pm2_5_avg,
    max(aqi) as aqi_max,
    count(*) filter (where is_above_who_guideline) as days_above_who,
    count(*) filter (where aqi > 150) as days_unhealthy,
    avg(wind_speed_avg_kmh) as wind_speed_avg_kmh
from {{ ref('fct_air_quality_daily') }}
group by all
