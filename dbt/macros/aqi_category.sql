{% macro aqi_category(aqi) -%}
    case
        when {{ aqi }} is null then null
        when {{ aqi }} <= 50 then 'Good'
        when {{ aqi }} <= 100 then 'Moderate'
        when {{ aqi }} <= 150 then 'Unhealthy for Sensitive Groups'
        when {{ aqi }} <= 200 then 'Unhealthy'
        when {{ aqi }} <= 300 then 'Very Unhealthy'
        else 'Hazardous'
    end
{%- endmacro %}
