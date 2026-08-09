from fastapi import FastAPI

from app.api.routes import auth, users

app = FastAPI(
    title="EmotionOps AI",
    description="Event/API gateway for the EmotionOps AI data platform (Phase 1: foundation)",
    version="0.1.0",
)

app.include_router(auth.router)
app.include_router(users.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
