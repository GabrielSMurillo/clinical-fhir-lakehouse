{# "Patient/123" -> "123" #}
{% macro reference_id(path, resource_type) -%}
    nullif(replace(raw ->> '{{ path }}', '{{ resource_type }}/', ''), '')
{%- endmacro %}

{# Drop the trailing SNOMED semantic tag: "Asthma (disorder)" -> "Asthma" #}
{% macro clean_display(column) -%}
    trim(regexp_replace({{ column }}, '\s*\((disorder|finding|situation|procedure|regime/therapy|morphologic abnormality|person|qualifier value)\)$', ''))
{%- endmacro %}

{% macro bronze_resource(resource) -%}
select
    raw ->> '$.id' as resource_id,
    raw ->> '$.resourceType' as resource_type,
    raw
from (select json as raw from {{ source('synthea', resource) }})
{%- endmacro %}

{# FHIR dateTime -> UTC timestamp. A direct cast to timestamp would ignore the offset. #}
{% macro fhir_timestamp(path, column='raw') -%}
    cast({{ column }} ->> '{{ path }}' as timestamptz) at time zone 'UTC'
{%- endmacro %}
