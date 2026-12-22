select lab_id from {{ ref('silver_labs') }} where value_number is null and value_text is null
