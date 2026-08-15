
  create view `emotionops_warehouse`.`stg_dim_user__dbt_tmp`
    
    
  as (
    select user_key, source_user_id, email, full_name
from emotionops_warehouse.dim_user
  );