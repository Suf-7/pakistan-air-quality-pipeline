{#
  US EPA air quality index for a 24-hour mean PM2.5 (breakpoints from the May 2024 update).
  The mean is truncated to one decimal first, as the EPA method requires.
  Above 325.4 the last segment is extended, so the index can pass 500.
#}
{% macro pm2_5_to_aqi(column) -%}
    {%- set segments = [
        (0.0, 9.0, 0, 50),
        (9.1, 35.4, 51, 100),
        (35.5, 55.4, 101, 150),
        (55.5, 125.4, 151, 200),
        (125.5, 225.4, 201, 300),
        (225.5, 325.4, 301, 500),
    ] -%}
    {#- floor() on a decimal, because floor(35.5 * 10) on a double can land on 354. -#}
    {%- set c = "(floor(cast(" ~ column ~ " as decimal(12, 4)) * 10) / 10)" -%}
    cast(round(case
        {%- for c_low, c_high, i_low, i_high in segments %}
        {% if loop.last %}else{% else %}when {{ c }} <= {{ c_high }} then{% endif %}
            ({{ i_high }} - {{ i_low }}) / ({{ c_high }} - {{ c_low }}) * ({{ c }} - {{ c_low }}) + {{ i_low }}
        {%- endfor %}
    end) as integer)
{%- endmacro %}
