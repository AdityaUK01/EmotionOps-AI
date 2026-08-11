"""
PySpark batch job: reads raw emotion events from S3 (or a local path
for testing), applies data quality validation, deduplicates, and
writes cleaned records to a processed zone as partitioned Parquet.

Records that fail validation are NOT silently dropped - they're
written to a separate rejected zone with a reason attached.

Can be run standalone via spark-submit, or adapted into an AWS Glue
job by wrapping the SparkSession creation with GlueContext - the
transformation logic itself (run, apply_data_quality_checks) doesn't
need to change.
"""
import argparse
import sys

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)

RAW_SCHEMA = StructType(
    [
        StructField("event_id", IntegerType(), True),
        StructField("message_id", IntegerType(), True),
        StructField("conversation_id", IntegerType(), True),
        StructField("user_id", IntegerType(), True),
        StructField("sender", StringType(), True),
        StructField("content", StringType(), True),
        StructField("emotion", StringType(), True),
        StructField("secondary_emotion", StringType(), True),
        StructField("sentiment", StringType(), True),
        StructField("intensity", DoubleType(), True),
        StructField("confidence", DoubleType(), True),
        StructField("model_version", StringType(), True),
        StructField("created_at", StringType(), True),
    ]
)

VALID_EMOTIONS = {
    "happy", "sad", "angry", "fear", "surprise", "disgust", "neutral", "frustrated",
}
VALID_SENTIMENTS = {"positive", "negative", "neutral"}


def build_spark_session(app_name: str = "emotionops-dq") -> SparkSession:
    return SparkSession.builder.appName(app_name).getOrCreate()


def apply_data_quality_checks(df):
    def flag(condition, message):
        return F.when(condition, F.lit(message))

    df = df.withColumn(
        "_r_required",
        flag(
            F.col("event_id").isNull()
            | F.col("message_id").isNull()
            | F.col("conversation_id").isNull()
            | F.col("user_id").isNull()
            | F.col("emotion").isNull()
            | F.col("sentiment").isNull(),
            "missing_required_field",
        ),
    )
    df = df.withColumn(
        "_r_confidence",
        flag(
            (F.col("confidence") < 0) | (F.col("confidence") > 1) | F.col("confidence").isNull(),
            "confidence_out_of_range",
        ),
    )
    df = df.withColumn(
        "_r_intensity",
        flag(
            (F.col("intensity") < 0) | (F.col("intensity") > 1) | F.col("intensity").isNull(),
            "intensity_out_of_range",
        ),
    )
    df = df.withColumn(
        "_r_emotion",
        flag(~F.col("emotion").isin(list(VALID_EMOTIONS)), "invalid_emotion_label"),
    )
    df = df.withColumn(
        "_r_sentiment",
        flag(~F.col("sentiment").isin(list(VALID_SENTIMENTS)), "invalid_sentiment_label"),
    )
    df = df.withColumn(
        "_r_content",
        flag((F.col("content").isNull()) | (F.trim(F.col("content")) == ""), "empty_content"),
    )

    reason_cols = ["_r_required", "_r_confidence", "_r_intensity", "_r_emotion", "_r_sentiment", "_r_content"]
    df = df.withColumn("dq_failure_reason", F.concat_ws(";", *[F.col(c) for c in reason_cols]))
    df = df.withColumn(
        "dq_failure_reason",
        F.when(F.col("dq_failure_reason") == "", None).otherwise(F.col("dq_failure_reason")),
    )
    return df.drop(*reason_cols)


def run(spark, input_path: str, processed_output_path: str, rejected_output_path: str) -> dict:
    raw_df = spark.read.schema(RAW_SCHEMA).json(input_path)
    total_count = raw_df.count()

    deduped_df = raw_df.dropDuplicates(["event_id"])
    dedup_dropped = total_count - deduped_df.count()

    checked_df = apply_data_quality_checks(deduped_df)
    passed_df = checked_df.filter(F.col("dq_failure_reason").isNull()).drop("dq_failure_reason")
    failed_df = checked_df.filter(F.col("dq_failure_reason").isNotNull())

    passed_df = passed_df.withColumn("dt", F.to_date("created_at"))

    passed_count = passed_df.count()
    failed_count = failed_df.count()

    print("=" * 60)
    print(f"Raw records read:         {total_count}")
    print(f"Duplicate events dropped: {dedup_dropped}")
    print(f"Passed data quality:      {passed_count}")
    print(f"Failed data quality:      {failed_count}")
    print("=" * 60)

    if passed_count > 0:
        passed_df.write.mode("append").partitionBy("dt").parquet(processed_output_path)
    if failed_count > 0:
        failed_df.write.mode("append").json(rejected_output_path)

    return {
        "total": total_count,
        "duplicates_dropped": dedup_dropped,
        "passed": passed_count,
        "failed": failed_count,
    }


def main():
    parser = argparse.ArgumentParser(description="EmotionOps AI - raw to processed data quality job")
    parser.add_argument("--input", required=True, help="S3 or local path to raw JSON emotion events")
    parser.add_argument("--processed-output", required=True, help="S3 or local path for cleaned Parquet output")
    parser.add_argument("--rejected-output", required=True, help="S3 or local path for rejected records (JSON)")
    args = parser.parse_args()

    spark = build_spark_session()
    try:
        stats = run(spark, args.input, args.processed_output, args.rejected_output)
        if stats["total"] == 0:
            print("No input records found - nothing to process.")
            sys.exit(0)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()