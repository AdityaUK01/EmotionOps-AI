
  
    

  create  table
    `emotionops_warehouse`.`mart_daily_emotion_trends__dbt_tmp`
    
    
      as
    
    (
      select
    d.full_date,
    d.day_name,
    d.is_weekend,
    e.emotion_label,
    e.sentiment,
    count(*) as event_count,
    round(avg(f.confidence), 4) as avg_confidence,
    round(avg(f.intensity), 4) as avg_intensity
from `emotionops_warehouse`.`stg_emotion_events` f
join `emotionops_warehouse`.`stg_dim_date` d on f.date_key = d.date_key
join `emotionops_warehouse`.`stg_dim_emotion` e on f.emotion_key = e.emotion_key
group by d.full_date, d.day_name, d.is_weekend, e.emotion_label, e.sentiment
    )

  