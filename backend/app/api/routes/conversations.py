from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.seed import DEFAULT_MODEL_VERSION
from app.database.session import get_db
from app.models.conversation import Conversation
from app.models.emotion_event import EmotionEvent
from app.models.message import Message
from app.models.user import User
from app.schemas.conversation import ConversationCreate, ConversationOut
from app.schemas.message import MessageCreate, MessageOut
from app.services.emotion_classifier import classify_emotion
from app.services.s3_ingest import upload_raw_emotion_event

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.post("", response_model=ConversationOut, status_code=201)
def create_conversation(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convo = Conversation(user_id=current_user.id, title=payload.title)
    db.add(convo)
    db.commit()
    db.refresh(convo)
    return convo


@router.post("/{conversation_id}/messages", response_model=MessageOut, status_code=201)
def send_message(
    conversation_id: int,
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convo = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")

    message = Message(
        conversation_id=convo.id,
        sender=payload.sender,
        content=payload.content,
        message_length=len(payload.content),
    )
    db.add(message)
    db.flush()

    result = classify_emotion(payload.content)
    event = EmotionEvent(
        message_id=message.id,
        user_id=current_user.id,
        conversation_id=convo.id,
        emotion=result["emotion"],
        secondary_emotion=result["secondary_emotion"],
        sentiment=result["sentiment"],
        intensity=result["intensity"],
        confidence=result["confidence"],
        model_version=DEFAULT_MODEL_VERSION,
    )
    db.add(event)
    db.commit()
    db.refresh(message)
    db.refresh(event)

    upload_raw_emotion_event(
        event_id=event.id,
        payload={
            "event_id": event.id,
            "message_id": message.id,
            "conversation_id": convo.id,
            "user_id": current_user.id,
            "sender": message.sender,
            "content": message.content,
            "emotion": event.emotion,
            "secondary_emotion": event.secondary_emotion,
            "sentiment": event.sentiment,
            "intensity": event.intensity,
            "confidence": event.confidence,
            "model_version": event.model_version,
            "created_at": message.created_at,
        },
    )

    return message


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
def list_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convo = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return convo.messages