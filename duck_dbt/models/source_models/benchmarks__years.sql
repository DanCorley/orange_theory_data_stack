select
  years.year
  , years.is_participated
  , years.in_progress
  , years._dlt_root_id
  , years._dlt_parent_id
  , years._dlt_list_idx
  , years._dlt_id
from
  {{ source('orange_theory_raw', 'benchmarks__years') }} as years
inner join
  {{ ref('benchmarks') }} as benchmarks
  on years._dlt_parent_id = benchmarks._dlt_id
