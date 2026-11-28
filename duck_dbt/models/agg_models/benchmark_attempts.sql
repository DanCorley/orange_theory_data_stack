{{ config(materialized='view') }}

with benchmark as (

  select * from {{ ref('benchmark_activity') }}

)
, histories as (

  select * from {{ ref('benchmark_activity__challenge_histories') }}

)
, attempts as (

  select * from {{ ref('benchmark_activity__challenge_histories__benchmark_histories') }}

)

select
  benchmark.challenge_name
  , benchmark.equipment_name
  , benchmark.metric_entry__title as metric_title
  , benchmark.metric_entry__entry_type as entry_type
  , benchmark.unit
  , benchmark.best_record
  , benchmark.last_record
  , benchmark.previous_record
  , histories.challenge_id
  , histories.start_date
  , histories.end_date
  , histories.total_result
  , histories.is_finished
  , attempts.result as attempt_result
  , attempts.date_created as attempt_at
  , attempts.class_time
  , attempts.class_name
  , attempts.coach_name
  , attempts.weight_lbs
  , attempts._dlt_id as attempt_id
  , case
    when benchmark.metric_entry__entry_type = 'Time'
      then
        try_cast(split_part(attempts.result, ':', 1) as double) * 60
        + try_cast(split_part(attempts.result, ':', 2) as double)
    else try_cast(attempts.result as double)
  end as result_value
  , case
    when benchmark.metric_entry__entry_type = 'Time' then 'seconds'
    else benchmark.unit
  end as result_unit
from
  benchmark
inner join
  histories
  on benchmark._dlt_id = histories._dlt_parent_id
inner join
  attempts
  on histories._dlt_id = attempts._dlt_parent_id
