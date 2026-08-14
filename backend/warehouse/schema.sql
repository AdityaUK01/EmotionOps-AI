-- EmotionOps AI - Analytical Warehouse Schema (Phase 5)
--
-- Star schema: one fact table (emotion events) surrounded by
-- dimension tables (date, user, emotion). Built in MySQL rather than
-- Redshift for cost reasons during development.
--
-- Run this against a NEW database, separate from the operational
-- emotionops database used by the live app.

CREATE TABLE IF NOT EXISTS dim_date (
    date_key        INT PRIMARY KEY,
    full_date       DATE NOT NULL,
    year            SMALLINT NOT NULL,
    month           TINYINT NOT NULL,
    day             TINYINT NOT NULL,
    day_of_week     TINYINT NOT NULL,
    day_name        VARCHAR(9) NOT NULL,
    is_weekend      BOOLEAN NOT NULL,
    UNIQUE KEY uq_dim_date_full_date (full_date)
);

CREATE TABLE IF NOT EXISTS dim_user (
    user_key        INT AUTO_INCREMENT PRIMARY KEY,
    source_user_id  INT NOT NULL,
    email           VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255),
    UNIQUE KEY uq_dim_user_source_id (source_user_id)
);

CREATE TABLE IF NOT EXISTS dim_emotion (
    emotion_key     INT AUTO_INCREMENT PRIMARY KEY,
    emotion_label   VARCHAR(32) NOT NULL,
    sentiment       VARCHAR(16) NOT NULL,
    UNIQUE KEY uq_dim_emotion_label (emotion_label)
);

CREATE TABLE IF NOT EXISTS fact_emotion_events (
    event_key           BIGINT AUTO_INCREMENT PRIMARY KEY,
    source_event_id      INT NOT NULL,
    date_key             INT NOT NULL,
    user_key              INT NOT NULL,
    emotion_key           INT NOT NULL,
    message_id             INT NOT NULL,
    conversation_id         INT NOT NULL,
    intensity                DECIMAL(5,4) NOT NULL,
    confidence                DECIMAL(5,4) NOT NULL,
    model_version               VARCHAR(64) NOT NULL,
    created_at                    DATETIME NOT NULL,

    UNIQUE KEY uq_fact_source_event (source_event_id),
    KEY idx_fact_date (date_key),
    KEY idx_fact_user (user_key),
    KEY idx_fact_emotion (emotion_key),

    CONSTRAINT fk_fact_date FOREIGN KEY (date_key) REFERENCES dim_date (date_key),
    CONSTRAINT fk_fact_user FOREIGN KEY (user_key) REFERENCES dim_user (user_key),
    CONSTRAINT fk_fact_emotion FOREIGN KEY (emotion_key) REFERENCES dim_emotion (emotion_key)
);