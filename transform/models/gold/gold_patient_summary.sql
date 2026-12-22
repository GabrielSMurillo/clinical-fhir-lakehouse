-- One row per patient: current picture across all encounters.
with encounters as (
    select
        patient_id,
        cast(count(*) as integer) as encounter_count,
        cast(count(*) filter (where class_name = 'Emergency') as integer) as emergency_count,
        cast(max(started_at) as date) as last_encounter_date
    from {{ ref('silver_encounters') }}
    group by patient_id
),

active_conditions as (
    select patient_id, list(distinct condition_name order by condition_name) as active_conditions
    from {{ ref('silver_conditions') }}
    where clinical_status = 'active'
    group by patient_id
),

active_medications as (
    select patient_id, list(distinct medication_name order by medication_name) as active_medications
    from {{ ref('silver_medications') }}
    where status = 'active'
    group by patient_id
),

latest_a1c as (
    select patient_id, arg_max(value_number, (measured_at, lab_id)) as latest_hba1c_percent
    from {{ ref('silver_labs') }}
    where loinc_code = '4548-4'
    group by patient_id
)

select
    patients.patient_id,
    patients.gender,
    patients.birth_date,
    patients.is_deceased,
    coalesce(encounters.encounter_count, 0) as encounter_count,
    coalesce(encounters.emergency_count, 0) as emergency_count,
    encounters.last_encounter_date,
    coalesce(active_conditions.active_conditions, []) as active_conditions,
    coalesce(active_medications.active_medications, []) as active_medications,
    latest_a1c.latest_hba1c_percent
from {{ ref('silver_patients') }} as patients
left join encounters using (patient_id)
left join active_conditions using (patient_id)
left join active_medications using (patient_id)
left join latest_a1c using (patient_id)
