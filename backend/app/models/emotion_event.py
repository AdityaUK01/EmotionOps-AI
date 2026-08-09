from datetime import datetime

from sqlalchemy import String, Float, Integer, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class EmotionEvent(Base):
    __tablename__ = "emotion_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("messages.id"), nullable=False, unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id"), nullable=False, index=True
    )
    emotion: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    secondary_emotion: Mapped[str] = mapped_column(String(32), nullable=True)
    sentiment: Mapped[str] = mapped_column(String(16), nullable=False)
    intensity: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    intent: Mapped[str] = mapped_column(String(64), nullable=True)
    model_version: Mapped[str] = mapped_column(
        ForeignKey("model_versions.version_name"), nullable=False
    )
    tokens_used: Mapped[int] = mapped_column(Integer, nullable=True)
    response_latency_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)

    message = relationship("Message", back_populates="emotion_event")
