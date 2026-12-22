select
    resource_id as lab_id,
    {{ reference_id('$.subject.reference', 'Patient') }} as patient_id,
    {{ reference_id('$.encounter.reference', 'Encounter') }} as encounter_id,
    raw ->> '$.code.coding[0].code' as loinc_code,
    raw ->> '$.code.coding[0].display' as lab_name,
    cast(raw ->> '$.valueQuantity.value' as double) as value_number,
    raw ->> '$.valueQuantity.unit' as unit,
    coalesce(
        raw ->> '$.valueCodeableConcept.coding[0].display',
        raw ->> '$.valueString'
    ) as value_text,
    {{ fhir_timestamp('$.effectiveDateTime') }} as measured_at
from {{ ref('bronze_observation') }}
where raw ->> '$.category[0].coding[0].code' = 'laboratory'
