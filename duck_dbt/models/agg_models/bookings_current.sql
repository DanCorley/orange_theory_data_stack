with ranked_bookings as (

  select
    *
    , row_number() over (
      partition by class__id
      order by
        canceled asc nulls last
        , updated_at desc nulls last
        , created_at desc nulls last
        , booking_id desc
    ) as booking_rank
  from
    {{ ref('bookings') }}
  where
    class__id is not null

)

select *
from
  ranked_bookings
where
  booking_rank = 1
