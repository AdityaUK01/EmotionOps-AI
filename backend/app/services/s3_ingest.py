import json
import logging
from datetime import datetime, timezone

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import settings

logger = logging.getLogger(__name__)


def _get_s3_client():
    return boto3.client("s3", region_name=settings.AWS_REGION)


def upload_raw_emotion_event(event_id: int, payload: dict) -> bool:
    if not settings.AWS_S3_BUCKET:
        logger.warning("AWS_S3_BUCKET not configured - skipping S3 ingestion")
        return False

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    key = f"raw/emotion_events/dt={today}/event_{event_id}.json"

    try:
        client = _get_s3_client()
        client.put_object(
            Bucket=settings.AWS_S3_BUCKET,
            Key=key,
            Body=json.dumps(payload, default=str).encode("utf-8"),
            ContentType="application/json",
        )
        logger.info(f"Ingested event {event_id} to s3://{settings.AWS_S3_BUCKET}/{key}")
        return True
    except (BotoCoreError, ClientError) as exc:
        logger.error(f"S3 ingestion failed for event {event_id}: {exc}")
        return False