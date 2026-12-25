from functools import lru_cache
from langchain_groq import ChatGroq

from app.config.settings import get_settings

settings = get_settings()
LLM_MODEL = settings.LLM_MODEL
LLM_VISION_MODEL = settings.LLM_VISION_MODEL

@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    return ChatGroq(
        model=settings.LLM_MODEL,
        api_key=settings.GROQ_API_KEY.get_secret_value(),
        temperature=0,
        max_retries=2,
    )



@lru_cache(maxsize=1)
def get_vision_llm():
    return ChatGroq(
        model=settings.LLM_VISION_MODEL,
        api_key=settings.GROQ_API_KEY.get_secret_value(),
        temperature=0,
        max_retries=2,
    )    