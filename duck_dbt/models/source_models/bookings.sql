select
  * exclude (id, member_id, workout__id)
  , id as booking_id
  , member_id as member_uuid
  , case when has_workout then workout__id end as class_history_uuid
from
  {{ source('orange_theory_raw', 'bookings') }}
