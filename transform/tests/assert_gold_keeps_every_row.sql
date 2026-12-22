-- Joins in gold must neither drop nor duplicate rows.
select 'encounters' as grain
where (select count(*) from {{ ref('gold_encounter_summary') }}) <> (select count(*) from {{ ref('bronze_encounter') }})
union all
select 'patients'
where (select count(*) from {{ ref('gold_patient_summary') }}) <> (select count(*) from {{ ref('bronze_patient') }})
