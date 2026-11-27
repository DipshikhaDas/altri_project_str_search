import logging
from typing import NamedTuple

import httpx
from pydantic import ValidationError

from app.models import ClientSignals

logger = logging.getLogger(__name__)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class LlmResult(NamedTuple):
    signals: ClientSignals
    prompt_tokens: int
    completion_tokens: int


def extract(
    messages: list[dict[str, str]], http: httpx.Client, api_key: str, model: str
) -> LlmResult | None:
    body = {
        "model": model,
        "messages": messages,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "client_signals",
                "strict": True,
                "schema": ClientSignals.model_json_schema(),
            },
        },
        "provider": {"require_parameters": True},
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    try:
        response = http.post(OPENROUTER_URL, json=body, headers=headers)
        response.raise_for_status()
        data = response.json()
        choice = data["choices"][0]
        content = choice["message"]["content"]
        if not content:
            logger.warning(
                "OpenRouter returned no content: model=%s finish_reason=%s native_finish_reason=%s reasoning_chars=%d",
                data.get("model"),
                choice.get("finish_reason"),
                choice.get("native_finish_reason"),
                len(choice["message"].get("reasoning") or ""),
            )
            return None
        parsed = ClientSignals.model_validate_json(content)
        usage = data.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or 0)
    except (httpx.HTTPError, KeyError, IndexError, TypeError, AttributeError, ValueError, ValidationError) as exc:
        logger.warning("OpenRouter extraction failed: %s", exc)
        return None
    return LlmResult(parsed, prompt_tokens, completion_tokens)
