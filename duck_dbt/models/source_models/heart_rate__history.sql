select
  history._dlt_id as dlt_record_id
  , history._dlt_parent_id as dlt_parent_id
  , history.max_hr__type
  , history.max_hr__value
  , history.zones__gray__start_bpm
  , history.zones__gray__end_bpm
  , history.zones__blue__start_bpm
  , history.zones__blue__end_bpm
  , history.zones__green__start_bpm
  , history.zones__green__end_bpm
  , history.zones__orange__start_bpm
  , history.zones__orange__end_bpm
  , history.zones__red__start_bpm
  , history.zones__red__end_bpm
  , history.change_from_previous
  , history.change_bucket
  , history.assigned_at
  , history._dlt_root_id
  , history._dlt_list_idx
from
  {{ source('orange_theory_raw', 'heart_rate__history') }} as history
inner join
  {{ ref('heart_rate') }} as heart_rate
  on history._dlt_parent_id = heart_rate.dlt_record_id
