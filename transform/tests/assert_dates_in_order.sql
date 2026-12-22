-- Nothing may end before it starts.
select condition_id as id from {{ ref('silver_conditions') }} where abated_at < onset_at
union all
select encounter_id from {{ ref('silver_encounters') }} where ended_at < started_at
