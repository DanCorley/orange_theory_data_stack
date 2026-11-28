{{ config(materialized='view') }}

select
  challenge_name
  , equipment_name
  , metric_entry__title as metric_title
  , metric_entry__entry_type as entry_type
  , unit
  , best_record
  , last_record
  , previous_record
from
  {{ ref('benchmark_activity') }}
