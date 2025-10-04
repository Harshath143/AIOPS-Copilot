# app/groq_client.py
import logging
import requests
from typing import Optional
from app.config import GROQ_API_KEY, GROQ_MODEL

logger = logging.getLogger(__name__)

def ask_groq(prompt: str, timeout: int = 30) -> str:
    """
    Call Groq chat completions endpoint and return assistant content.
    """
    if not GROQ_API_KEY:
        logger.error("GROQ_API_KEY not set")
        return "Missing GROQ_API_KEY in environment"

    url = "https://api.groq.com/openai/v1/chat/completions"
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": "You are an incident coach."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 500,
    }
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=timeout)
        resp.raise_for_status()
        j = resp.json()
        # safe extraction with fallbacks
        choices = j.get("choices") or []
        if not choices:
            logger.error("Groq returned no choices: %s", j)
            return "Groq API returned no choices"
        message = choices[0].get("message") or {}
        content = message.get("content", "").strip()
        return content
    except Exception as e:
        logger.exception("Groq API call failed: %s", e)
        return f"Groq API call failed: {e}"
