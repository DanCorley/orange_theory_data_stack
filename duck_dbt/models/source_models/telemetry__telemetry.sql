select
  telemetry_rows._dlt_id as dlt_record_id
  , telemetry_rows._dlt_parent_id as dlt_parent_id
  , telemetry_rows._dlt_root_id
  , telemetry_rows.relative_timestamp
  , telemetry_rows.hr
  , telemetry_rows.agg_splats
  , telemetry_rows.agg_calories
  , telemetry_rows.row_data__row_speed
  , telemetry_rows.row_data__row_pps
  , telemetry_rows.row_data__row_spm
  , telemetry_rows.row_data__agg_row_distance
  , telemetry_rows.row_data__row_pace
  , telemetry_rows.tread_data__tread_speed
  , telemetry_rows.tread_data__tread_incline
  , telemetry_rows.tread_data__agg_tread_distance
  , telemetry_rows._dlt_list_idx
from
  {{ source('orange_theory_raw', 'telemetry__telemetry') }} as telemetry_rows
inner join
  {{ ref('telemetry') }} as telemetry
  on telemetry_rows._dlt_parent_id = telemetry.dlt_record_id
