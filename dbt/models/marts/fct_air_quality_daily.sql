with daily as (
    select
        city_id,
        date_local,
        count(*) as hours_observed,
        avg(pm2_5) as pm2_5_avg,
        max(pm2_5) as pm2_5_max,
        avg(pm10) as pm10_avg,
        avg(nitrogen_dioxide) as nitrogen_dioxide_avg,
        avg(temperature_c) as temperature_avg_c,
        avg(humidity_pct) as humidity_avg_pct,
        avg(wind_speed_kmh) as wind_speed_avg_kmh,
        sum(precipitation_mm) as precipitation_mm
    from {{ ref('fct_air_quality_hourly') }}
    group by city_id, date_local
),

scored as (
    select
        *,
        {{ pm2_5_to_aqi('pm2_5_avg') }} as aqi
    from daily
    where hours_observed >= {{ var('min_hours_per_day') }}
)

select
    *,
    {{ aqi_category('aqi') }} as aqi_category,
    pm2_5_avg > {{ var('who_pm2_5_daily') }} as is_above_who_guideline
from scored
