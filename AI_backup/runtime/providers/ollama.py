"""Ollama provider — connects to a local Ollama server."""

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

logger = logging.getLogger("AI.Runtime.Providers.Ollama")


class OllamaProvider(BaseProvider):
    """Provider that talks to a locally-running Ollama instance."""

    def __init__(self, config: Dict[str, Any]) -> None:
        super().__init__(config)
        self._base_url: str = config.get(
            "base_url", "http://localhost:11434/api/chat"
        )

    def chat(self, messages: List[ChatMessage]) -> ChatResponse:
        """Send a chat request to Ollama's /api/chat endpoint."""
        payload = {
            "model": self._model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "options": {
                "temperature": self._temperature,
            },
        }

        last_error: Exception | None = None
        for attempt in range(1, self._max_retries + 1):
            try:
                response = requests.post(
                    self._base_url,
                    json=payload,
                    timeout=self._timeout,
                )
                response.raise_for_status()
                data = response.json()

                content = data["message"]["content"]

                # Ollama provides token counts at the top level
                usage = {
                    "prompt_tokens": data.get("prompt_eval_count", 0),
                    "completion_tokens": data.get("eval_count", 0),
                    "total_tokens": data.get("prompt_eval_count", 0)
                    + data.get("eval_count", 0),
                }

                return ChatResponse(
                    content=content,
                    model=self._model,
                    provider="ollama",
                    usage=usage,
                )

            except requests.RequestException as exc:
                last_error = exc
                logger.warning(
                    "Ollama request failed (attempt %d/%d): %s",
                    attempt,
                    self._max_retries,
                    exc,
                )
                if attempt < self._max_retries:
                    import time

                    time.sleep(1.0)

        raise RuntimeError(
            f"Ollama request failed after {self._max_retries} retries: {last_error}"
        )

    def count_tokens(self, text: str) -> int:
        """Simple token estimate: roughly 4 characters per token."""
        return len(text) // 4


# Auto-register so the factory can find this provider.
register_provider("ollama", OllamaProvider)