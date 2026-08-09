from datetime import datetime

from pydantic import BaseModel


class ConversationCreate(BaseModel):
    title: str | None = None


class ConversationOut(BaseModel):
    id: int
    title: str | None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True