"""
Warehouse loader for the EmotionOps AI analytical warehouse (Phase 5).
Reads the cleaned Parquet output from the Phase 4 PySpark job and
loads it into a star schema. Rows referencing a user_id that does not
exist in the operational DB are skipped and logged, not treated as a
fatal error - a missing foreign key should not take down the whole load.
"""
import argparse

import pandas as pd
from sqlalchemy import create_engine, text

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def build_date_key(dt: pd.Timestamp) -> int:
    return int(dt.strftime("%Y%m%d"))


def upsert_dim_date(warehouse_engine, dates: pd.Series) -> None:
    unique_dates = pd.to_datetime(dates).dt.normalize().unique()
    with warehouse_engine.begin() as conn:
        for d in unique_dates:
            d = pd.Timestamp(d)
            conn.execute(
                text(
                    """
                    INSERT INTO dim_date
                        (date_key, full_date, year, month, day, day_of_week, day_name, is_weekend)
                    VALUES
                        (:date_key, :full_date, :year, :month, :day, :dow, :day_name, :is_weekend)
                    ON DUPLICATE KEY UPDATE date_key = date_key
                    """
                ),
                {
                    "date_key": build_date_key(d),
                    "full_date": d.date(),
                    "year": d.year,
                    "month": d.month,
                    "day": d.day,
                    "dow": d.isoweekday(),
                    "day_name": DAY_NAMES[d.isoweekday() - 1],
                    "is_weekend": d.isoweekday() in (6, 7),
                },
            )


def upsert_dim_user(warehouse_engine, operational_engine, user_ids: pd.Series) -> dict:
    unique_ids = [int(u) for u in user_ids.unique()]
    if not unique_ids:
        return {}

    with operational_engine.connect() as conn:
        placeholders = ", ".join(f":id{i}" for i in range(len(unique_ids)))
        params = {f"id{i}": uid for i, uid in enumerate(unique_ids)}
        rows = conn.execute(
            text(f"SELECT id, email, full_name FROM users WHERE id IN ({placeholders})"),
            params,
        ).fetchall()

    with warehouse_engine.begin() as conn:
        for row in rows:
            conn.execute(
                text(
                    """
                    INSERT INTO dim_user (source_user_id, email, full_name)
                    VALUES (:source_id, :email, :full_name)
                    ON DUPLICATE KEY UPDATE email = VALUES(email), full_name = VALUES(full_name)
                    """
                ),
                {"source_id": row.id, "email": row.email, "full_name": row.full_name},
            )
        key_rows = conn.execute(text("SELECT user_key, source_user_id FROM dim_user")).fetchall()

    return {r.source_user_id: r.user_key for r in key_rows}


def upsert_dim_emotion(warehouse_engine, emotions: pd.DataFrame) -> dict:
    unique_pairs = emotions[["emotion", "sentiment"]].drop_duplicates()
    with warehouse_engine.begin() as conn:
        for _, row in unique_pairs.iterrows():
            conn.execute(
                text(
                    """
                    INSERT INTO dim_emotion (emotion_label, sentiment)
                    VALUES (:label, :sentiment)
                    ON DUPLICATE KEY UPDATE sentiment = VALUES(sentiment)
                    """
                ),
                {"label": row["emotion"], "sentiment": row["sentiment"]},
            )
        key_rows = conn.execute(text("SELECT emotion_key, emotion_label FROM dim_emotion")).fetchall()

    return {r.emotion_label: r.emotion_key for r in key_rows}


def load_fact_table(warehouse_engine, df: pd.DataFrame, user_key_map: dict, emotion_key_map: dict) -> dict:
    inserted = 0
    skipped_rows = []
    with warehouse_engine.begin() as conn:
        for _, row in df.iterrows():
            uid = int(row["user_id"])
            if uid not in user_key_map:
                skipped_rows.append((int(row["event_id"]), uid))
                continue

            created = pd.to_datetime(row["created_at"])
            conn.execute(
                text(
                    """
                    INSERT INTO fact_emotion_events
                        (source_event_id, date_key, user_key, emotion_key, message_id,
                         conversation_id, intensity, confidence, model_version, created_at)
                    VALUES
                        (:event_id, :date_key, :user_key, :emotion_key, :message_id,
                         :conversation_id, :intensity, :confidence, :model_version, :created_at)
                    ON DUPLICATE KEY UPDATE source_event_id = source_event_id
                    """
                ),
                {
                    "event_id": int(row["event_id"]),
                    "date_key": build_date_key(created),
                    "user_key": user_key_map[uid],
                    "emotion_key": emotion_key_map[row["emotion"]],
                    "message_id": int(row["message_id"]),
                    "conversation_id": int(row["conversation_id"]),
                    "intensity": float(row["intensity"]),
                    "confidence": float(row["confidence"]),
                    "model_version": row["model_version"],
                    "created_at": created.to_pydatetime(),
                },
            )
            inserted += 1
    return {"inserted": inserted, "skipped": skipped_rows}


def run(processed_parquet_path: str, operational_db_url: str, warehouse_db_url: str) -> dict:
    df = pd.read_parquet(processed_parquet_path)
    if df.empty:
        return {"loaded": 0}

    operational_engine = create_engine(operational_db_url)
    warehouse_engine = create_engine(warehouse_db_url)

    upsert_dim_date(warehouse_engine, df["created_at"])
    user_key_map = upsert_dim_user(warehouse_engine, operational_engine, df["user_id"])
    emotion_key_map = upsert_dim_emotion(warehouse_engine, df[["emotion", "sentiment"]])
    fact_result = load_fact_table(warehouse_engine, df, user_key_map, emotion_key_map)

    return {
        "loaded": fact_result["inserted"],
        "skipped": fact_result["skipped"],
        "users": len(user_key_map),
        "emotions": len(emotion_key_map),
    }


def main():
    parser = argparse.ArgumentParser(description="Load processed emotion events into the warehouse star schema")
    parser.add_argument("--processed-path", required=True)
    parser.add_argument("--operational-db", required=True)
    parser.add_argument("--warehouse-db", required=True)
    args = parser.parse_args()

    stats = run(args.processed_path, args.operational_db, args.warehouse_db)
    print(f"Loaded {stats.get('loaded', 0)} fact rows, "
          f"{stats.get('users', 0)} distinct users, "
          f"{stats.get('emotions', 0)} distinct emotion labels")
    skipped = stats.get("skipped", [])
    if skipped:
        print(f"Skipped {len(skipped)} row(s) referencing unknown user_id (not present in operational DB):")
        for event_id, uid in skipped:
            print(f"  - event_id={event_id}, user_id={uid}")


if __name__ == "__main__":
    main()
