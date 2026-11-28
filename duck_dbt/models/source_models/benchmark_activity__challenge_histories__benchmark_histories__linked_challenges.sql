select
  linked_challenges.challenge_category_id
  , linked_challenges.challenge_sub_category_id
  , linked_challenges.logo_url
  , linked_challenges.challenge_name
  , linked_challenges._dlt_root_id
  , linked_challenges._dlt_parent_id
  , linked_challenges._dlt_list_idx
  , linked_challenges._dlt_id
from
  {{ source(
    'orange_theory_raw',
    'benchmark_activity__challenge_histories__benchmark_histories__linked_challenges'
  ) }} as linked_challenges
inner join
  {{ ref('benchmark_activity__challenge_histories__benchmark_histories') }} as benchmark_histories
  on linked_challenges._dlt_parent_id = benchmark_histories._dlt_id
