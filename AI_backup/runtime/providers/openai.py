"""OpenAI provider — connects to the OpenAI API."""

from __future__ import annotations

import logging
from typing import Any, Dict, List

import requests

from AI.runtime.providers.base import (
    BaseProvider,
    ChatMessage,
    ChatResponse,
    register_provider,
)

logger = logging.getLogger("AI.Runtime.Providers.OpenAI")


class OpenAIProvider(BaseProvider):
    """Provider that talks to the OpenAI chat completion API."""

    def __init__(self, config: Dict[str, Any]) -> None:
        super().__init__(config)
        self._api_key: str = config["api_key"]
        self._base_url: str = config.get(
            "base_url", "https://api.openai.com/v1/chat/completions"
        )

    def chat(self, messages: List[ChatMessage]) -> ChatResponse:
        """Send a chat request to OpenAI's chat completions endpoint."""
        payload = {
            "model": self._model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": self._temperature,
        }

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        last_error: Exception | None = None
        for attempt in range(1, self._max_retries + 1):
            try:
                response = requests.post(
                    self._base_url,
                    json=payload,
                    headers=headers,
                    timeout=self._timeout,
                )
                response.raise_for_status()
                data = response.json()

                choice = data["choices"][0]
                content = choice["message"]["content"]

                usage = {
                    "prompt_tokens": data.get("usage", {}).get("prompt_tokens", 0),
                    "completion_tokens": data.get("usage", {}).get(
                        "completion_tokens", 0
                    ),
                    "total_tokens": data.get("usage", {}).get("total_tokens", 0),
                }

                return ChatResponse(
                    content=content,
                    model=self._model,
                    provider="openai",
                    usage=usage,
                )

            except requests.RequestException as exc:
                last_error = exc
                logger.warning(
                    "OpenAI request failed (attempt %d/%d): %s",
                    attempt,
                    self._max_retries,
                    exc,
                )
                if attempt < self._max_retries:
                    import time

                    time.sleep(1.0)

        raise RuntimeError(
            f"OpenAI request failed after {self._max_retries} retries: {last_error}"
        )

    def count_tokens(self, text: str) -> int:
        """Simple token estimate: roughly 4 characters per token."""
        return len(text) // 4


# Auto-register so the factory can find this provider.
register_provider("openai", OpenAIProvider)