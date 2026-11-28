select
  histories.studio_name
  , histories.equipment_id
  , histories.result
  , histories.date_created
  , histories.date_updated
  , histories.class_time
  , histories.class_id
  , histories.substitute_id
  , histories.weight_lbs
  , histories.class_name
  , histories.coach_name
  , histories.coach_image_url
  , histories._dlt_root_id
  , histories._dlt_parent_id
  , histories._dlt_list_idx
  , histories._dlt_id
from
  {{ source('orange_theory_raw', 'benchmark_activity__challenge_histories__benchmark_histories') }} as histories
inner join
  {{ ref('benchmark_activity__challenge_histories') }} as challenge_histories
  on histories._dlt_parent_id = challenge_histories._dlt_id
