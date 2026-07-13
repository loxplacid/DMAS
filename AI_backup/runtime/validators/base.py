"""Validator base class and chain — agents validate their responses through these."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List

from AI.runtime.schemas.response import AgentResponse

logger = logging.getLogger("AI.Runtime.Validators")


@dataclass
class ValidationResult:
    """Result of running a single validator."""
    passed: bool
    messages: List[str] = field(default_factory=list)


class Validator(ABC):
    """Abstract base for all validators.

    A validator inspects an agent's response and returns a ValidationResult.
    """

    @abstractmethod
    def validate(
        self, response: AgentResponse, context: Dict[str, Any]
    ) -> ValidationResult:
        """Check *response* against role-specific rules.

        Args:
            response: The agent's output to validate.
            context: Pipeline context (stage, task, etc.).

        Returns:
            A ValidationResult with pass/fail and human-readable messages.
        """


class ValidatorChain:
    """Runs multiple validators in sequence, collecting all errors."""

    def __init__(self, validators: List[Validator]) -> None:
        self._validators = validators

    def validate(
        self, response: AgentResponse, context: Dict[str, Any]
    ) -> AgentResponse:
        """Run every registered validator, accumulating errors on the response.

        Args:
            response: The agent response to validate.
            context: Pipeline context.

        Returns:
            The same response with ``valid`` updated and ``errors`` populated.
        """
        all_passed = True
        all_messages: List[str] = []

        for validator in self._validators:
            result = validator.validate(response, context)
            if not result.passed:
                all_passed = False
                all_messages.extend(result.messages)

        response.valid = all_passed
        response.errors = all_messages
        if not all_passed:
            logger.warning(
                "Validation failed (%d error(s)): %s",
                len(all_messages),
                "; ".join(all_messages),
            )
        else:
            logger.debug("All validators passed")

        return response
