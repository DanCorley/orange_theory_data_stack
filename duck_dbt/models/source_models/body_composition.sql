select
  * exclude (scan_result_uu_id, member_uu_id)
  , scan_result_uu_id as scan_result_uuid
  , member_uu_id as member_uuid
from
  {{ source('orange_theory_raw', 'body_composition') }}
