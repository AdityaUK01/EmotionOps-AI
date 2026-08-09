from fastapi import FastAPI

from app.api.routes import auth, conversations, users
from app.core.seed import ensure_default_model_version
from app.database.session import SessionLocal

app = FastAPI(
    title="EmotionOps AI",
    description="Event/API gateway for the EmotionOps AI data platform (Phase 1-2: foundation + emotion engine)",
    version="0.2.0",
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(conversations.router)


@app.on_event("startup")
def on_startup():
    db = SessionLocal()
    try:
        ensure_default_model_version(db)
    finally:
        db.close()


@app.get("/health")
def health_check():
    return {"status": "ok"}