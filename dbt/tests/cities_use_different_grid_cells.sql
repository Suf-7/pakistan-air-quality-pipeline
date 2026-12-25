-- The air quality model has a grid of roughly 45 km, so two nearby cities can get the same
-- numbers (Islamabad and Rawalpindi do). Such a pair would look like two independent
-- cities in every chart, so fail if any two match exactly over the last 30 days.
with recent as (
    select city_id, observed_at_utc, pm2_5
    from {{ ref('fct_air_quality_hourly') }}
    where observed_at_utc > (
        select max(observed_at_utc) - interval 30 day from {{ ref('fct_air_quality_hourly') }}
    )
)

select
    a.city_id as city_a,
    b.city_id as city_b,
    count(*) as shared_hours
from recent as a
inner join recent as b
    on a.observed_at_utc = b.observed_at_utc
    and a.city_id < b.city_id
group by all
having count(*) >= 24
    and count(*) filter (where a.pm2_5 != b.pm2_5) = 0
