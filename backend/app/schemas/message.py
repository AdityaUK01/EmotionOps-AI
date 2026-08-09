from datetime import datetime

from pydantic import BaseModel, Field


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    sender: str = Field(default="user", pattern="^(user|system)$")


class EmotionEventOut(BaseModel):
    model_config = {"protected_namespaces": (), "from_attributes": True}

    emotion: str
    secondary_emotion: str | None
    sentiment: str
    intensity: float
    confidence: float
    model_version: str


class MessageOut(BaseModel):
    id: int
    conversation_id: int
    sender: str
    content: str
    created_at: datetime
    emotion_event: EmotionEventOut | None = None

    class Config:
        from_attributes = True