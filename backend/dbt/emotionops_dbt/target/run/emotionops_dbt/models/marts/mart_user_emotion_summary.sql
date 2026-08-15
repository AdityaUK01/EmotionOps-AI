
  
    

  create  table
    `emotionops_warehouse`.`mart_user_emotion_summary__dbt_tmp`
    
    
      as
    
    (
      select
    u.email,
    u.full_name,
    count(*) as total_events,
    round(avg(f.confidence), 4) as avg_confidence,
    sum(case when e.sentiment = 'positive' then 1 else 0 end) as positive_count,
    sum(case when e.sentiment = 'negative' then 1 else 0 end) as negative_count,
    sum(case when e.sentiment = 'neutral' then 1 else 0 end) as neutral_count,
    round(100.0 * sum(case when e.sentiment = 'positive' then 1 else 0 end) / count(*), 1) as positive_pct,
    round(100.0 * sum(case when e.sentiment = 'negative' then 1 else 0 end) / count(*), 1) as negative_pct
from `emotionops_warehouse`.`stg_emotion_events` f
join `emotionops_warehouse`.`stg_dim_user` u on f.user_key = u.user_key
join `emotionops_warehouse`.`stg_dim_emotion` e on f.emotion_key = e.emotion_key
group by u.email, u.full_name
    )

  