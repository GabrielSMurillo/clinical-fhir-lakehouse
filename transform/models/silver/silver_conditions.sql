select
    resource_id as condition_id,
    {{ reference_id('$.subject.reference', 'Patient') }} as patient_id,
    {{ reference_id('$.encounter.reference', 'Encounter') }} as encounter_id,
    raw ->> '$.code.coding[0].code' as snomed_code,
    {{ clean_display("raw ->> '$.code.coding[0].display'") }} as condition_name,
    raw ->> '$.clinicalStatus.coding[0].code' as clinical_status,
    {{ fhir_timestamp('$.onsetDateTime') }} as onset_at,
    {{ fhir_timestamp('$.abatementDateTime') }} as abated_at
from {{ ref('bronze_condition') }}
