"""
Shared Gemini LLM chat-completion client (OpenAI-compatible API).
Logs the first 500 characters of every prompt and surfaces real errors instead of silent fallbacks.
"""

from __future__ import annotations
import logging
from typing import Dict, List, Optional, Tuple

from app.core.config import settings

logger = logging.getLogger(__name__)

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


def chat_complete(
    messages: List[Dict[str, str]],
    max_tokens: int = 900,
    temperature: float = 0.4,
) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Call Gemini chat completions.
    Returns (content, model_used, error_message).
    """
    user_preview = next((m.get("content", "") for m in messages if m.get("role") == "user"), "")
    logger.info(f"[LLM PROMPT preview (first 500 chars)]:\n{user_preview[:500]}")

    if not settings.GEMINI_API_KEY:
        err = "GEMINI_API_KEY is not configured in backend/.env."
        logger.error(f"Gemini call skipped: {err}")
        return None, None, err

    try:
        from openai import OpenAI
        client = OpenAI(base_url=GEMINI_BASE_URL, api_key=settings.GEMINI_API_KEY)
        resp = client.chat.completions.create(
            model=settings.GEMINI_MODEL,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        text = (resp.choices[0].message.content or "").strip()
        if not text:
            err = "Gemini returned an empty response."
            logger.error(err)
            return None, None, err
        return text, settings.GEMINI_MODEL, None
    except Exception as e:
        err = f"Gemini API error: {e}"
        logger.error(err)
        return None, None, err
