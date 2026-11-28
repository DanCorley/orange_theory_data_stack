select
  years.year
  , years.is_participated
  , years.in_progress
  , years._dlt_root_id
  , years._dlt_parent_id
  , years._dlt_list_idx
  , years._dlt_id
from
  {{ source('orange_theory_raw', 'challenges__years') }} as years
inner join
  {{ ref('challenges') }} as challenges
  on years._dlt_parent_id = challenges._dlt_id
