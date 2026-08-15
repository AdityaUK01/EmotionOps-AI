
  create view `emotionops_warehouse`.`stg_dim_date__dbt_tmp`
    
    
  as (
    select date_key, full_date, year, month, day, day_of_week, day_name, is_weekend
from emotionops_warehouse.dim_date
  );