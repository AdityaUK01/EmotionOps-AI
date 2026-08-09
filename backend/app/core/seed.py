from sqlalchemy.orm import Session

from app.models.model_version import ModelVersion

DEFAULT_MODEL_VERSION = "emotion-distilroberta-v1"


def ensure_default_model_version(db: Session) -> None:
    existing = (
        db.query(ModelVersion)
        .filter(ModelVersion.version_name == DEFAULT_MODEL_VERSION)
        .first()
    )
    if not existing:
        db.add(
            ModelVersion(
                version_name=DEFAULT_MODEL_VERSION,
                description="HF j-hartmann/emotion-english-distilroberta-base",
                is_active=True,
            )
        )
        db.commit()