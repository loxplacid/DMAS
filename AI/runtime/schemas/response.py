"""Structured response schema — every agent returns JSON, not markdown.

This eliminates fragile parsing and gives every stage a predictable contract.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

logger = logging.getLogger("AI.Runtime.Schemas")


class ValidationError(Exception):
    """Raised when an agent response fails schema validation."""


@dataclass
class ResponseSchema:
    """Expected structure for every agent's output.

    Agents **must** return JSON that conforms to these fields.
    """

    summary: str = ""
    """Human-readable summary of what was done."""

    files: List[str] = field(default_factory=list)
    """Files created, modified, or read during this stage."""

    warnings: List[str] = field(default_factory=list)
    """Warnings or concerns raised during execution."""

    next_state: Optional[str] = None
    """The next pipeline stage to transition to (for branching logic)."""

    changes: List[Dict[str, Any]] = field(default_factory=list)
    """Structured list of changes, each with ``file``, ``action``, ``detail``."""

    artifacts: Dict[str, Any] = field(default_factory=dict)
    """Arbitrary structured data produced by the agent."""

    confidence: float = 1.0
    """Agent confidence in the output (0.0 — 1.0)."""

    @classmethod
    def from_json(cls, raw: str) -> ResponseSchema:
        """Parse a JSON string into a ResponseSchema.

        Args:
            raw: JSON string from the LLM.

        Returns:
            A validated ResponseSchema.

        Raises:
            ValidationError: If the JSON is malformed or missing required fields.
        """
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValidationError(f"Invalid JSON in agent response: {exc}") from exc

        if not isinstance(data, dict):
            raise ValidationError("Agent response must be a JSON object")

        return cls(
            summary=data.get("summary", ""),
            files=data.get("files", []),
            warnings=data.get("warnings", []),
            next_state=data.get("next_state"),
            changes=data.get("changes", []),
            artifacts=data.get("artifacts", {}),
            confidence=float(data.get("confidence", 1.0)),
        )

    def to_json(self, indent: int = 2) -> str:
        """Serialize to a pretty-printed JSON string."""
        return json.dumps(asdict(self), indent=indent, ensure_ascii=False)

    def is_valid(self) -> bool:
        """Quick validation — at minimum a summary must exist."""
        return bool(self.summary.strip())


@dataclass
class AgentResponse:
    """Full response from an agent execution, wrapping the schema with metadata."""

    schema: ResponseSchema
    raw: str
    """Original raw text from the LLM (before JSON extraction)."""

    valid: bool = True
    """Whether the response passed schema validation."""

    errors: List[str] = field(default_factory=list)
    """Validation error messages, if any."""

    token_usage: Dict[str, int] = field(default_factory=dict)
    """Token usage from the provider call."""
