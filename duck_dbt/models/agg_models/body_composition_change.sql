{{ config(materialized='view') }}

with scans as (

  select * from {{ ref('body_composition') }}

)
, first_scan as (

  select * from scans
  order by test_datetime asc limit 1

)
, last_scan as (

  select * from scans
  order by test_datetime desc limit 1

)

select
  last_scan.test_datetime as last_scan_at
  , last_scan.weight - first_scan.weight as weight_change
  , last_scan.pbf - first_scan.pbf as body_fat_percent_change
  , last_scan.lbm - first_scan.lbm as lean_body_mass_change
  , last_scan.smm - first_scan.smm as skeletal_muscle_mass_change
  , last_scan.bfm - first_scan.bfm as body_fat_mass_change
  , last_scan.bmi__v_double - first_scan.bmi__v_double as bmi_change
from last_scan, first_scan
