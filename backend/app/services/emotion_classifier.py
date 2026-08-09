"""
Emotion classification service.

Uses a pretrained transformer (j-hartmann/emotion-english-distilroberta-base)
rather than training a model from scratch, per the project's stated
non-goals. The model is loaded lazily on first use and cached for the
life of the process - the first classification call after startup will
be slow (model load), subsequent calls are fast.
"""
from functools import lru_cache

from transformers import pipeline

MODEL_NAME = "j-hartmann/emotion-english-distilroberta-base"

EMOTION_LABEL_MAP = {
    "joy": "happy",
    "sadness": "sad",
    "anger": "angry",
    "fear": "fear",
    "surprise": "surprise",
    "disgust": "disgust",
    "neutral": "neutral",
}

SENTIMENT_MAP = {
    "happy": "positive",
    "surprise": "positive",
    "neutral": "neutral",
    "sad": "negative",
    "angry": "negative",
    "fear": "negative",
    "disgust": "negative",
    "frustrated": "negative",
}

FRUSTRATION_KEYWORDS = {
    "ugh", "annoying", "frustrated", "frustrating", "fed up", "sick of",
    "tired of", "again", "still not", "not working", "doesn't work",
    "keeps failing", "why won't",
}


@lru_cache(maxsize=1)
def _get_pipeline():
    return pipeline("text-classification", model=MODEL_NAME, top_k=None)


def classify_emotion(text: str) -> dict:
    clf = _get_pipeline()
    raw_results = clf(text)[0]
    ranked = sorted(raw_results, key=lambda r: r["score"], reverse=True)

    top = ranked[0]
    second = ranked[1] if len(ranked) > 1 else None

    label = EMOTION_LABEL_MAP.get(top["label"], "neutral")
    confidence = float(top["score"])

    lowered = text.lower()
    if label == "angry" and any(kw in lowered for kw in FRUSTRATION_KEYWORDS):
        label = "frustrated"

    secondary_label = EMOTION_LABEL_MAP.get(second["label"]) if second else None
    if secondary_label == label:
        secondary_label = None

    sentiment = SENTIMENT_MAP.get(label, "neutral")

    return {
        "emotion": label,
        "secondary_emotion": secondary_label,
        "sentiment": sentiment,
        "intensity": round(confidence, 4),
        "confidence": round(confidence, 4),
    }