-- One row per encounter: what was recorded at that visit, plus a text version for search.
with conditions as (
    select encounter_id, list(distinct condition_name order by condition_name) as conditions
    from {{ ref('silver_conditions') }}
    group by encounter_id
),

medications as (
    select encounter_id, list(distinct medication_name order by medication_name) as medications
    from {{ ref('silver_medications') }}
    group by encounter_id
),

key_lab_values as (
    select
        labs.encounter_id,
        key_labs.short_name,
        key_labs.sort_order,
        arg_max(
            key_labs.short_name || ' ' || cast(round(labs.value_number, 1) as varchar) || ' ' || labs.unit,
            (labs.measured_at, labs.lab_id)
        ) as lab_label
    from {{ ref('silver_labs') }} as labs
    inner join {{ ref('key_labs') }} as key_labs using (loinc_code)
    where labs.value_number is not null
    group by all
),

labs as (
    select encounter_id, list(lab_label order by sort_order) as key_labs
    from key_lab_values
    group by encounter_id
),

joined as (
    select
        encounters.encounter_id,
        encounters.patient_id,
        cast(encounters.started_at as date) as encounter_date,
        encounters.class_name,
        encounters.encounter_type,
        encounters.reason,
        patients.gender,
        cast(date_sub('year', patients.birth_date, cast(encounters.started_at as date)) as integer)
            as age_at_encounter,
        coalesce(conditions.conditions, []) as conditions,
        coalesce(medications.medications, []) as medications,
        coalesce(labs.key_labs, []) as key_labs
    from {{ ref('silver_encounters') }} as encounters
    inner join {{ ref('silver_patients') }} as patients using (patient_id)
    left join conditions using (encounter_id)
    left join medications using (encounter_id)
    left join labs using (encounter_id)
)

select
    *,
    concat_ws(
        ' ',
        class_name || ' visit in ' || strftime(encounter_date, '%B %Y') || '.',
        'Patient: ' || age_at_encounter || '-year-old ' || gender || '.',
        'Visit type: ' || encounter_type || '.',
        'Reason: ' || reason || '.',
        case when len(conditions) > 0 then 'Diagnoses and findings: ' || array_to_string(conditions, '; ') || '.' end,
        case when len(medications) > 0 then 'Medications ordered: ' || array_to_string(medications, '; ') || '.' end,
        case when len(key_labs) > 0 then 'Key labs: ' || array_to_string(key_labs, '; ') || '.' end
    ) as summary_text
from joined
