"""Base agent abstraction and registry — every pipeline stage runs through an Agent."""

from __future__ import annotations

import hashlib
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type

from AI.runtime.providers.base import BaseProvider, ChatMessage
from AI.runtime.schemas.response import AgentResponse, ResponseSchema
from AI.runtime.validators.base import ValidatorChain

logger = logging.getLogger("AI.Runtime.Agents")


class BaseAgent(ABC):
    """Abstract agent that owns a role, an LLM provider, and a validator chain.

    Subclasses override ``role`` and may customise ``build_prompt()``.
    """

    def __init__(
        self,
        provider: BaseProvider,
        validators: Optional[ValidatorChain] = None,
    ) -> None:
        self._provider = provider
        self._validators = validators or ValidatorChain([])

    @property
    @abstractmethod
    def role(self) -> str:
        """Agent role key (e.g. ``"architect"``, ``"backend"``)."""

    def execute(self, task: str, context: Dict[str, Any]) -> AgentResponse:
        """Run the agent: build prompt → call LLM → validate → return.

        Args:
            task: The task description for this pipeline stage.
            context: Pipeline context dict (stage, state, task_id, cached_docs, etc.).

        Returns:
            A validated AgentResponse.
        """
        start = time.monotonic()
        messages = self.build_prompt(task, context)

        logger.info(
            "Agent '%s' executing — %d messages, %d chars",
            self.role,
            len(messages),
            sum(len(m.content) for m in messages),
        )

        llm_response = self._provider.chat(messages)
        elapsed = time.monotonic() - start

        # Parse structured JSON from LLM output
        try:
            schema = ResponseSchema.from_json(llm_response.content)
        except Exception:
            # If JSON parsing fails, wrap the raw content as a free-form response
            schema = ResponseSchema(
                summary=llm_response.content[:200],
                artifacts={"raw": llm_response.content},
            )

        response = AgentResponse(
            schema=schema,
            raw=llm_response.content,
            valid=True,
            token_usage=llm_response.usage,
        )

        # Run validators
        response = self._validators.validate(response, context)

        duration_ms = int((elapsed * 1000))
        logger.info(
            "Agent '%s' finished — valid=%s, errors=%d, duration=%dms, tokens=%d",
            self.role,
            response.valid,
            len(response.errors),
            duration_ms,
            llm_response.usage.get("total_tokens", 0),
        )

        return response

    def build_prompt(self, task: str, context: Dict[str, Any]) -> List[ChatMessage]:
        """Construct the message list for this agent.

        Can be overridden by subclasses that need a specialised prompt structure.
        """
        system_parts: List[str] = []

        # Role definition
        agent_prompt = context.get("agent_prompt", "")
        if agent_prompt:
            system_parts.append(agent_prompt)

        # Cached context documents
        cached = context.get("cached_docs", {})
        for doc_name, doc_content in cached.items():
            if doc_content:
                system_parts.append(f"--- {doc_name} ---\n{doc_content}")

        # Output schema instruction
        system_parts.append(
            "You MUST respond with valid JSON only, using this schema:\n"
            '{\n  "summary": "...",\n  "files": [],\n  "warnings": [],\n'
            '  "next_state": null,\n  "changes": [],\n'
            '  "artifacts": {},\n  "confidence": 1.0\n}'
        )

        system_text = "\n\n".join(system_parts)

        return [
            ChatMessage(role="system", content=system_text),
            ChatMessage(role="user", content=task),
        ]

    def count_tokens(self, text: str) -> int:
        """Delegate token counting to the provider."""
        return self._provider.count_tokens(text)


# ── Registry ────────────────────────────────────────────────────────────────


class AgentRegistry:
    """Maps role names to agent instances.

    Usage::

        registry = AgentRegistry()
        registry.register("architect", architect_instance)
        agent = registry.get("architect")
    """

    def __init__(self) -> None:
        self._agents: Dict[str, BaseAgent] = {}

    def register(self, role: str, agent: BaseAgent) -> None:
        """Register an agent instance for *role*."""
        self._agents[role.lower()] = agent
        logger.debug("Registered agent: %s", role)

    def get(self, role: str) -> BaseAgent:
        """Lookup an agent by role key."""
        agent = self._agents.get(role.lower())
        if agent is None:
            raise KeyError(
                f"No agent registered for role '{role}'. "
                f"Registered: {list(self._agents)}"
            )
        return agent

    def has(self, role: str) -> bool:
        """Check if an agent is registered for *role*."""
        return role.lower() in self._agents

    def list_roles(self) -> List[str]:
        """Return every registered role name."""
        return list(self._agents)
