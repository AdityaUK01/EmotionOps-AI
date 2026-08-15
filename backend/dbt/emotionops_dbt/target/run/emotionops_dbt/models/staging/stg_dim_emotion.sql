
  create view `emotionops_warehouse`.`stg_dim_emotion__dbt_tmp`
    
    
  as (
    select emotion_key, emotion_label, sentiment
from emotionops_warehouse.dim_emotion
  );