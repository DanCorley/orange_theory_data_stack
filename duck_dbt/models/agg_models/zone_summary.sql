{{ config(materialized='view') }}

with totals as (

  select
    booking_id
    , sum(minutes_in_zone) as total_minutes
  from
    {{ ref('zone_minutes') }}
  group by
    booking_id

)

select
  zone_minutes.booking_id
  , zone_minutes.zone
  , zone_minutes.minutes_in_zone
  , zone_minutes.minutes_in_zone / nullif(totals.total_minutes, 0) as percent_minutes_in_zone
  , zone_minutes.class_started_at
  , zone_minutes.class_name
  , zone_minutes.class_type
  , zone_minutes.coach_name
from
  {{ ref('zone_minutes') }} as zone_minutes
inner join
  totals
  on zone_minutes.booking_id = totals.booking_id
