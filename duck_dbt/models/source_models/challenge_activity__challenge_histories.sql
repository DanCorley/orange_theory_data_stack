select
  histories.challenge_objective
  , histories.challenge_id
  , histories.studio_id
  , histories.studio_name
  , histories.start_date
  , histories.end_date
  , histories.total_result
  , histories.is_finished
  , histories.benchmark_histories
  , histories._dlt_root_id
  , histories._dlt_parent_id
  , histories._dlt_list_idx
  , histories._dlt_id
from
  {{ source('orange_theory_raw', 'challenge_activity__challenge_histories') }} as histories
inner join
  {{ ref('challenge_activity') }} as challenge_activity
  on histories._dlt_parent_id = challenge_activity._dlt_id
