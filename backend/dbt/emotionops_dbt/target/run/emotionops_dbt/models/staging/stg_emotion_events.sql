
  create view `emotionops_warehouse`.`stg_emotion_events__dbt_tmp`
    
    
  as (
    select
    event_key,
    source_event_id,
    date_key,
    user_key,
    emotion_key,
    message_id,
    conversation_id,
    intensity,
    confidence,
    model_version,
    created_at
from emotionops_warehouse.fact_emotion_events
  );