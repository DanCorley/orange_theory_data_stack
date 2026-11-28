with summary_rows as (

  -- `bookings_current` already resolves the current booking per class, so we
  -- only use it to map the workout to the current booking.
  select distinct on (performance_summaries.id)
    performance_summaries.id as performance_summary_id
    , performance_summaries._bookings_id as booking_id
    , performance_summaries.details__zone_time_minutes__gray as gray
    , performance_summaries.details__zone_time_minutes__blue as blue
    , performance_summaries.details__zone_time_minutes__green as green
    , performance_summaries.details__zone_time_minutes__orange as orange
    , performance_summaries.details__zone_time_minutes__red as red
    , bookings.class__starts_at_local as class_started_at
    , bookings.class__name as class_name
    , bookings.class__type as class_type
    , bookings.class__coach__first_name as coach_name
  from
    {{ source('orange_theory_raw', 'performance_summaries') }} as performance_summaries
  inner join
    {{ ref('bookings_current') }} as bookings
    on performance_summaries.id = bookings.class_history_uuid
  order by
    performance_summaries.id
    , (performance_summaries._bookings_id = bookings.booking_id) desc

)
, unpivoted as (

  unpivot summary_rows
  on gray, blue, green, orange, red
  into
  name zone
  value minutes_in_zone

)

select
  booking_id
  , zone
  , max(minutes_in_zone) as minutes_in_zone
  , min(class_started_at) as class_started_at
  , min(class_name) as class_name
  , min(class_type) as class_type
  , min(coach_name) as coach_name
from
  unpivoted
group by
  booking_id
  , zone
