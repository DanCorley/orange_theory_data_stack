{{ config(materialized='view') }}

with weekly as (

  select
    date_trunc('week', class__starts_at_local) as week_start
    , count(*) as classes
    , count(*) filter (where has_workout) as completed_classes
    , sum(workout__splat_points) as splat_points
    , avg(workout__splat_points) as avg_splat_points
    , sum(workout__calories_burned) as calories
    , avg(workout__calories_burned) as avg_calories
  from
    {{ ref('bookings_current') }}
  where
    class__starts_at_local < now()
    and not canceled
  group by
    week_start

)

select
  week_start
  , classes
  , completed_classes
  , splat_points
  , avg_splat_points
  , calories
  , avg_calories
  , avg(avg_splat_points) over (
    order by week_start
    rows between 3 preceding and current row
  ) as rolling_4w_avg_splat_points
from
  weekly
