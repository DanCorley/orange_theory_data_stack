select
  booking_id
  , zone
  , count(*) as row_count
from
  {{ ref('zone_minutes') }}
group by
  booking_id
  , zone
having
  count(*) > 1
