{# Landing windows overlap, so keep the most recently extracted row per city and hour. #}
{% macro latest_per_hour() -%}
    qualify row_number() over (
        partition by city_id, observed_at_utc
        order by extracted_at_utc desc
    ) = 1
{%- endmacro %}
