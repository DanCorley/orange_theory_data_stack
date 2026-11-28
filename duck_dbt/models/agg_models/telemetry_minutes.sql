{{ config(materialized='view') }}

with points as (

  select
    telemetry.class_history_uuid
    , telemetry.booking_id
    , telemetry.class_started_at
    , telemetry.class_name
    , telemetry.class_type
    , telemetry.coach_name
    , telemetry.studio_name
    , telemetry.max_hr as class_max_hr
    , telemetry_points.relative_timestamp
    , telemetry_points.hr
    , telemetry_points.agg_splats
    , telemetry_points.agg_calories
    , telemetry_points.row_data__row_speed
    , telemetry_points.row_data__agg_row_distance
    , telemetry_points.tread_data__tread_speed
    , telemetry_points.tread_data__tread_incline
    , telemetry_points.tread_data__agg_tread_distance
  from
    {{ ref('telemetry') }} as telemetry
  inner join
    {{ ref('telemetry__telemetry') }} as telemetry_points
    on telemetry_points.dlt_parent_id = telemetry.dlt_record_id

)

select
  class_history_uuid
  , class_started_at
  , class_name
  , class_type
  , coach_name
  , studio_name
  , cast(floor(relative_timestamp / 60.0) as integer) as minute_of_class
  , avg(hr) as avg_hr
  , max(hr) as max_hr
  , avg(tread_data__tread_speed) as avg_tread_speed
  , avg(tread_data__tread_incline) as avg_tread_incline
  , max(tread_data__agg_tread_distance) as max_tread_distance
  , avg(row_data__row_speed) as avg_row_speed
  , max(row_data__agg_row_distance) as max_row_distance
  , max(agg_splats) as splats
  , max(agg_calories) as calories
from
  points
group by
  class_history_uuid
  , class_started_at
  , class_name
  , class_type
  , coach_name
  , studio_name
  , minute_of_class
