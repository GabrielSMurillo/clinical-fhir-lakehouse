select
    resource_id as encounter_id,
    {{ reference_id('$.subject.reference', 'Patient') }} as patient_id,
    raw ->> '$.status' as status,
    raw ->> '$.class.code' as class_code,
    case raw ->> '$.class.code'
        when 'AMB' then 'Outpatient'
        when 'EMER' then 'Emergency'
        when 'IMP' then 'Inpatient'
        when 'VR' then 'Virtual'
        when 'HH' then 'Home health'
    end as class_name,
    {{ clean_display("raw ->> '$.type[0].text'") }} as encounter_type,
    raw ->> '$.reasonCode[0].coding[0].code' as reason_code,
    {{ clean_display("raw ->> '$.reasonCode[0].coding[0].display'") }} as reason,
    {{ fhir_timestamp('$.period.start') }} as started_at,
    {{ fhir_timestamp('$.period.end') }} as ended_at
from {{ ref('bronze_encounter') }}
