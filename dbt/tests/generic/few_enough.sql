{# Fails when a list of exceptions grows past what is known, so somebody has to look at it. #}
{% test few_enough(model, max_rows) %}
select count(*) as row_count
from {{ model }}
having count(*) > {{ max_rows }}
{% endtest %}
