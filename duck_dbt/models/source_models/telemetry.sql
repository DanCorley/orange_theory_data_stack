with telemetry as (

  select
    _dlt_id as dlt_record_id
    , _bookings_id as booking_id
    , class_history_uuid
    , class_start_time
    , member_uuid
    , max_hr
    , zones__gray__start_bpm
    , zones__gray__end_bpm
    , zones__blue__start_bpm
    , zones__blue__end_bpm
    , zones__green__start_bpm
    , zones__green__end_bpm
    , zones__orange__start_bpm
    , zones__orange__end_bpm
    , zones__red__start_bpm
    , zones__red__end_bpm
    , window_size
    , _dlt_load_id
  from
    {{ source('orange_theory_raw', 'telemetry') }}

)

select distinct on (telemetry.class_history_uuid)
  telemetry.*
  , bookings.class__starts_at_local as class_started_at
  , bookings.class__name as class_name
  , bookings.class__type as class_type
  , bookings.class__coach__first_name as coach_name
  , bookings.class__studio__name as studio_name
from
  telemetry
inner join
  {{ ref('bookings_current') }} as bookings
  on telemetry.class_history_uuid = bookings.class_history_uuid
order by
  telemetry.class_history_uuid
  , (telemetry.booking_id = bookings.booking_id) desc
