"""Base provider abstraction — every LLM backend implements this interface.

The rest of the codebase never knows which provider is in use.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("AI.Runtime.Providers")


@dataclass
class ChatMessage:
    """A single message in a chat conversation."""
    role: str  # "system" | "user" | "assistant"
    content: str
    name: Optional[str] = None


@dataclass
class ChatResponse:
    """Structured response from an LLM call."""
    content: str
    model: str
    provider: str
    usage: Dict[str, int] = field(default_factory=dict)
    """Keys: prompt_tokens, completion_tokens, total_tokens"""


class BaseProvider(ABC):
    """Abstract base for all LLM providers.

    Subclasses must implement ``chat()`` at minimum.
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        self._config = config
        self._model: str = config.get("model", "")
        self._temperature: float = float(config.get("temperature", 0.2))
        self._max_retries: int = int(config.get("max_retries", 3))
        self._timeout: int = int(config.get("timeout", 120))

    @abstractmethod
    def chat(self, messages: List[ChatMessage]) -> ChatResponse:
        """Send a list of messages and return the model's response.

        Args:
            messages: Conversation history in chronological order.

        Returns:
            A structured ChatResponse with content, model name, and token usage.
        """
        ...

    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """Estimate or exactly count tokens for the given text.

        Args:
            text: The input string.

        Returns:
            Token count estimate.
        """
        ...

    def name(self) -> str:
        """Return a human-readable provider name."""
        return type(self).__name__

    def model_name(self) -> str:
        """Return the configured model identifier."""
        return self._model


# ── Factory ─────────────────────────────────────────────────────────────────

_PROVIDER_REGISTRY: Dict[str, type] = {}


def register_provider(name: str, cls: type) -> None:
    """Register a provider class so the factory can find it."""
    _PROVIDER_REGISTRY[name.lower()] = cls


def get_provider(name: str, config: Dict[str, Any]) -> BaseProvider:
    """Factory: return a provider instance by name.

    Args:
        name: Short name — ``"openai"``, ``"lmstudio"``, ``"ollama"``, etc.
        config: Provider-specific configuration dict.

    Returns:
        An initialised provider instance.

    Raises:
        ValueError: If the name is not registered.
    """
    cls = _PROVIDER_REGISTRY.get(name.lower())
    if cls is None:
        raise ValueError(
            f"Unknown provider '{name}'. "
            f"Registered: {list(_PROVIDER_REGISTRY)}"
        )
    return cls(config)
