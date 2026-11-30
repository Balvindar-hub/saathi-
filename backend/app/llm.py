"""Optional local LLM (Ollama) used ONLY to make a safe template reply sound friendlier.
Never used for emergencies, parsing, or medical content. Off unless OLLAMA_URL is set and reachable."""
import re

import httpx
from pydantic import BaseModel, Field, ValidationError

from .config import settings


class FriendlyReply(BaseModel):
    reply: str = Field(min_length=1, max_length=280)


_BANNED = re.compile(r"\b(mg|ml|dose|dosage|prescri\w*|diagnos\w*|cure|treat\w*)\b", re.I)


async def ollama_available() -> bool:
    url = settings.ollama_url
    if not url:
        return False
    try:
        async with httpx.AsyncClient(timeout=1.0) as client:
            r = await client.get(url.rstrip("/") + "/api/tags")
        return r.status_code == 200
    except Exception:
        return False


async def friendly_reply(template_text: str, language: str) -> str | None:
    """Return a rephrased reply, or None (caller then uses the template). Never raises."""
    url = settings.ollama_url
    if not url:
        return None
    prompt = (
        "Rewrite this short message for an elderly person in a warm, respectful tone. "
        f"Keep the same language ({language}), keep every number unchanged, add no medical advice, "
        'and answer ONLY as JSON like {"reply": "..."}.\n\nMessage: ' + template_text
    )
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            r = await client.post(
                url.rstrip("/") + "/api/generate",
                json={"model": settings.ollama_model, "prompt": prompt, "stream": False, "format": "json"},
            )
        reply = FriendlyReply.model_validate_json(r.json()["response"]).reply.strip()
    except (httpx.HTTPError, ValidationError, KeyError, ValueError, TypeError):
        return None
    if _BANNED.search(reply):
        return None
    if not set(re.findall(r"\d+", template_text)) <= set(re.findall(r"\d+", reply)):
        return None  # the model changed or dropped a number: reject
    return reply
