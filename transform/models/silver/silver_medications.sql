-- A request names its drug inline or points to a Medication resource; both end up in the same columns.
with requests as (
    select
        *,
        {{ reference_id('$.medicationReference.reference', 'Medication') }} as medication_id
    from {{ ref('bronze_medication_request') }}
)

select
    requests.resource_id as medication_request_id,
    replace(requests.raw ->> '$.subject.reference', 'Patient/', '') as patient_id,
    replace(requests.raw ->> '$.encounter.reference', 'Encounter/', '') as encounter_id,
    coalesce(
        requests.raw ->> '$.medicationCodeableConcept.coding[0].code',
        medication.raw ->> '$.code.coding[0].code'
    ) as rxnorm_code,
    coalesce(
        requests.raw ->> '$.medicationCodeableConcept.coding[0].display',
        medication.raw ->> '$.code.coding[0].display'
    ) as medication_name,
    requests.raw ->> '$.status' as status,
    {{ fhir_timestamp('$.authoredOn', 'requests.raw') }} as authored_at
from requests
left join {{ ref('bronze_medication') }} as medication
    on requests.medication_id = medication.resource_id
