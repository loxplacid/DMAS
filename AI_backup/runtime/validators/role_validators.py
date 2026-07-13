"""Role-specific validators that enforce constraints per agent type."""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from AI.runtime.schemas.response import AgentResponse
from AI.runtime.validators.base import Validator, ValidationResult

logger = logging.getLogger("AI.Runtime.Validators.Role")


class ArchitectValidator(Validator):
    """Architect must not produce implementation files (.py, .css, .js, etc.)."""

    FORBIDDEN_EXTENSIONS = {".py", ".css", ".js", ".ts", ".tsx", ".jsx", ".cpp", ".h"}
    ALLOWED_EXTENSIONS = {".md", ".json", ".drawio", ".png", ".svg", ".yaml", ".yml", ".txt"}

    def validate(
        self, response: AgentResponse, context: Dict[str, Any]
    ) -> ValidationResult:
        errors: List[str] = []
        for filepath in response.schema.files:
            ext = _ext(filepath)
            if ext in self.FORBIDDEN_EXTENSIONS:
                errors.append(
                    f"Architect produced implementation file '{filepath}' "
                    f"(forbidden extension {ext})"
                )
        return ValidationResult(passed=len(errors) == 0, messages=errors)


class BackendValidator(Validator):
    """Backend must produce code files and must not produce UI files."""

    REQUIRED_EXTENSIONS = {".py"}
    UI_EXTENSIONS = {".ui", ".qml", ".css"}

    def validate(
        self, response: AgentResponse, context: Dict[str, Any]
    ) -> ValidationResult:
        errors: List[str] = []
        has_code = any(_ext(f) in self.REQUIRED_EXTENSIONS for f in response.schema.files)
        if not has_code and response.schema.files:
            errors.append(
                "Backend must produce at least one .py file"
            )
        for filepath in response.schema.files:
            if _ext(filepath) in self.UI_EXTENSIONS:
                errors.append(
                    f"Backend should not produce UI file '{filepath}'"
                )
        return ValidationResult(passed=len(errors) == 0, messages=errors)


class ReviewerValidator(Validator):
    """Reviewer summary must contain review-related keywords."""

    REVIEW_KEYWORDS = {"review", "approved", "changes", "feedback", "issues", "comments"}

    def validate(
        self, response: AgentResponse, context: Dict[str, Any]
    ) -> ValidationResult:
        summary_lower = response.schema.summary.lower()
        found = [kw for kw in self.REVIEW_KEYWORDS if kw in summary_lower]
        if not found:
            return ValidationResult(
                passed=False,
                messages=[
                    "Review summary must contain review-related keywords "
                    f"(e.g. {', '.join(self.REVIEW_KEYWORDS)})"
                ],
            )
        return ValidationResult(passed=True)


class QAValidator(Validator):
    """QA must have confidence >= 0.5 and a non-empty summary."""

    MIN_CONFIDENCE = 0.5

    def validate(
        self, response: AgentResponse, context: Dict[str, Any]
    ) -> ValidationResult:
        errors: List[str] = []
        if not response.schema.summary.strip():
            errors.append("QA summary must not be empty")
        if response.schema.confidence < self.MIN_CONFIDENCE:
            errors.append(
                f"QA confidence {response.schema.confidence:.2f} is below "
                f"minimum {self.MIN_CONFIDENCE}"
            )
        return ValidationResult(passed=len(errors) == 0, messages=errors)


def _ext(path: str) -> str:
    """Return the lowercase file extension, including the dot."""
    idx = path.rfind(".")
    return path[idx:].lower() if idx != -1 else ""
