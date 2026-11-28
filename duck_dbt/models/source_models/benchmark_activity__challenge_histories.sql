select
  histories.challenge_objective
  , histories.challenge_id
  , histories.studio_id
  , histories.studio_name
  , histories.start_date
  , histories.end_date
  , histories.total_result
  , histories.is_finished
  , histories._dlt_root_id
  , histories._dlt_parent_id
  , histories._dlt_list_idx
  , histories._dlt_id
from
  {{ source('orange_theory_raw', 'benchmark_activity__challenge_histories') }} as histories
inner join
  {{ ref('benchmark_activity') }} as benchmark_activity
  on histories._dlt_parent_id = benchmark_activity._dlt_id
