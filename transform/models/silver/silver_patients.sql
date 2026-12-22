-- Direct identifiers (name, SSN, address, phone) stay in bronze on purpose.
select
    resource_id as patient_id,
    raw ->> '$.gender' as gender,
    cast(raw ->> '$.birthDate' as date) as birth_date,
    {{ fhir_timestamp('$.deceasedDateTime') }} as deceased_at,
    deceased_at is not null as is_deceased
from {{ ref('bronze_patient') }}
