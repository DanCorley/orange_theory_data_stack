{{ config(materialized='view') }}

with challenges as (

  select * from {{ ref('challenge_activity') }}

)
, histories as (

  select * from {{ ref('challenge_activity__challenge_histories') }}

)

select
  challenges.challenge_name
  , challenges.equipment_name
  , challenges.metric_entry__title as metric_title
  , challenges.metric_entry__entry_type as entry_type
  , challenges.unit
  , challenges.best_record
  , challenges.last_record
  , challenges.previous_record
  , challenges.goals__goal as goal
  , challenges.goals__goal_period as goal_period
  , challenges.goals__overall_goal as overall_goal
  , challenges.goals__overall_goal_period as overall_goal_period
  , histories.start_date
  , histories.end_date
  , histories.total_result
  , histories.is_finished
from
  challenges
inner join
  histories
  on challenges._dlt_id = histories._dlt_parent_id
